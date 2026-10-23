EPIC-86 TIER D batch 03 (wave D1): 5 flows, ~1425 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0284#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0284#1/2 (tier D) - root scripts.governance.build_msip_shadow_design_contract_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> w -> _schema_md -> _fm_hint -> _dim_auth_md -> _interp_md -> _binding_md -> _json_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_msip_shadow_design_contract_v1:main  (scripts/governance/build_msip_shadow_design_contract_v1.py:41-632)  [WINDOW 41-390 of a 592-line function: names defined above line 41 are out of view - list them under Need to see, do not guess]
   41| def main() -> int:
   42|     from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, FEATURE_ORDER_HASH
   43| 
   44|     # ── MARKET_STATE_VECTOR_SCHEMA_V1 ──
   45|     dimensions = [
   46|         {
   47|             "dimension_id": "MSD-STRUCTURE",
   48|             "name": "structure_state",
   49|             "semantic": "Causal swing/structure regime snapshot (HH/LL/BOS/sweep presence)",
   50|             "dtype": "object",
   51|             "encoding": {
   52|                 "higher_high": "int8_0_1",
   53|                 "lower_low": "int8_0_1",
   54|                 "break_of_structure": "int8_neg1_0_1",
   55|                 "liquidity_sweep": "int8_neg1_0_1",
   56|                 "sweep_detected": "int8_0_1",
   57|             },
   58|             "nullability": "NaN/missing only if source feature missing; production pipeline assumes valid bars",
   59|             "temporal": "same_bar continuous; causal publication delay on swings (FC1-A)",
   60|             "confidence_representation": "optional float32 confidence ∈[0,1] per subfield; default 1.0 when exact",
   61|             "what_feed_candidates": [
   62|                 "swing_high", "swing_low", "higher_high", "lower_low",
   63|                 "break_of_structure", "liquidity_sweep", "sweep_detected", "double_sweep",
   64|             ],
   65|             "not_in_vector": ["CRT active_range refs", "CRT sweep_event object", "candidate_id"],
   66|         },
   67|         {
   68|             "dimension_id": "MSD-LIQUIDITY",
   69|             "name": "liquidity_state",
   70|             "semantic": "ATR-normalized distance/pressure to structural levels",
   71|             "dtype": "object",
   72|             "encoding": {
   73|                 "liquidity_distance": "float32_ge0",
   74|                 "liquidity_pressure_score": "float32",
   75|             },
   76|             "nullability": "NaN when atr*close<=0 or no finite level (FM-025 policy)",
   77|             "temporal": "same_bar continuous; depends on causal swings/BOS",
   78|             "confidence_representation": "1.0 if finite; 0.0 if NaN source",
   79|             "what_feed_candidates": ["liquidity_distance", "liquidity_pressure_score", "atr", "close"],
   80|             "not_in_vector": ["CRT range h_ref/l_ref as private levels unless published as WHAT"],
   81|             "parity_notes": "FM-025 provenance residual (UNRESOLVED_REMEDIATED) does not block shadow observation",
   82|         },
   83|         {
   84|             "dimension_id": "MSD-VOLATILITY",
   85|             "name": "volatility_state",
   86|             "semantic": "Canonical volatility regime + supporting ATR/vol ratio",
   87|             "dtype": "object",
   88|             "encoding": {
   89|                 "volatility_regime": "int8_0_1_2",
   90|                 "atr": "float32",
   91|                 "volatility_ratio": "float32",
   92|             },
   93|             "nullability": "warmup NaN for atr/ratio; regime may default per pipeline NaN→2 policy",
   94|             "temporal": "rolling causal (ATR14, rank200 for regime)",
   95|             "confidence_representation": "1.0 finite; 0.5 during warmup",
   96|             "what_feed_candidates": ["volatility_regime", "atr", "true_range", "volatility_ratio"],
   97|             "not_in_vector": ["CRT-local atr until parity audit PASS"],
   98|             "parity_gate": "CRT_LOCAL_MATH_PARITY_AUDIT_V1 must pass before deprecating CRT-local atr",
   99|         },
  100|         {
  101|             "dimension_id": "MSD-SESSION",
  102|             "name": "session_state",
  103|             "semantic": "Canonical pipeline session code + hour",
  104|             "dtype": "object",
  105|             "encoding": {
  106|                 "session": "int8_0_1_2",
  107|                 "hour_of_day": "int8_0_23",
  108|             },
  109|             "nullability": "invalid timestamps fail upstream (no soft NaT)",
  110|             "temporal": "same_bar pure transform of timestamp",
  111|             "confidence_representation": "1.0",
  112|             "what_feed_candidates": ["session", "hour_of_day", "timestamp"],
  113|             "not_in_vector": [
  114|                 "SESSION_MAP permutations",
  115|                 "dashboard 1-based labels",
  116|                 "CRT allowed_sessions policy decisions",
  117|             ],
  118|             "encoding_debt": "consumer encoding mismatches remain non-blocking for shadow emission",
  119|         },
  120|         {
  121|             "dimension_id": "MSD-TREND",
  122|             "name": "trend_state",
  123|             "semantic": "Canonical trend strength + bias; not dual_engine abs(ema_spread)",
  124|             "dtype": "object",
  125|             "encoding": {
  126|                 "trend_strength_z": "float32_signed",
  127|                 "trend_bias": "int8_neg1_0_1",
  128|                 "ema_fast": "float32",
  129|                 "ema_slow": "float32",
  130|             },
  131|             "nullability": "warmup NaN for nested rolling strength",
  132|             "temporal": "rolling causal",
  133|             "confidence_representation": "1.0 finite; 0.5 warmup",
  134|             "what_feed_candidates": ["trend_strength_z", "trend_bias", "ema_fast", "ema_slow"],
  135|             "not_in_vector": ["dual_engine local trend_strength_z", "CRT EMA until parity PASS"],
  136|             "parity_gate": "CRT_LOCAL_MATH_PARITY_AUDIT_V1 for ema_fast/ema_slow",
  137|         },
  138|         {
  139|             "dimension_id": "MSD-CANDLE_QUALITY",
  140|             "name": "candle_quality_state",
  141|             "semantic": "Body/range geometry quality (FM-010 body_ratio and related)",
  142|             "dtype": "object",
  143|             "encoding": {
  144|                 "body_ratio": "float32_0_1",
  145|                 "body_size": "float32",
  146|                 "wick_size": "float32",
  147|             },
  148|             "nullability": "finite under production OHLC",
  149|             "temporal": "same_bar",
  150|             "confidence_representation": "1.0",
  151|             "what_feed_candidates": ["body_ratio", "body_size", "wick_size", "upper_wick", "lower_wick"],
  152|             "not_in_vector": ["CRT displacement gate decision (HOW)"],
  153|             "parity_gate": "body_ratio CRT Candle property vs pipeline FM-010 parity",
  154|         },
  155|         {
  156|             "dimension_id": "MSD-CRT_PHASE_OBS",
  157|             "name": "crt_phase_observation",
  158|             "semantic": "READ-ONLY observation of current CRT state name if available to shadow runner",
  159|             "dtype": "object",
  160|             "encoding": {"crt_state": "enum_string_or_null", "observed": "bool"},
  161|             "nullability": "null when CRT not running / not bound for observation",
  162|             "temporal": "same_bar after CRT process when co-running; optional",
  163|             "confidence_representation": "1.0 when observed else 0.0",
  164|             "what_feed_candidates": [],
  165|             "not_in_vector": [
  166|                 "ability to mutate CRT",
  167|                 "candidate private memory dump",
  168|             ],
  169|             "role": "comparison join key only — NOT a MarketState driver of CRT",
  170|         },
  171|     ]
  172| 
  173|     msv_schema = {
  174|         "schema_id": "MARKET_STATE_VECTOR_SCHEMA_V1",
  175|         "schema_version": SCHEMA_VERSION,
  176|         "generated_at_utc": STAMP,
  177|         "vector_name": "MarketStateVector",
  178|         "authority": "research/governance design only — not implemented",
  179|         "task_class": "OBSERVATION_ONLY",
  180|         "architecture_decision": "C",
  181|         "architecture_ref": "docs/governance/crt_architecture_adjudication_v1/ARCHITECTURE_DECISION_RECORD_V1.json",
  182|         "top_level_fields": {
  183|             "schema_version": "string semver",
  184|             "symbol": "string",
  185|             "timeframe": "string",
  186|             "bar_timestamp": "ISO-8601 or pipeline timestamp string",
  187|             "bar_index": "int optional",
  188|             "dimensions": "object map dimension_id → dimension payload",
  189|             "provenance": "see SHADOW_PROVENANCE_CONTRACT_V1",
  190|             "shadow_flags": {
  191|                 "affects_crt": "MUST_BE_FALSE",
  192|                 "affects_execution": "MUST_BE_FALSE",
  193|                 "affects_events": "MUST_BE_FALSE",
  194|             },
  195|         },
  196|         "dimensions": dimensions,
  197|         "explicitly_not_in_market_state_vector": [
  198|             "CRT EngineState private fields (sweep_event, displacement_candle, pending_*, active_trade)",
  199|             "candidate_id / death_reason / single-candidate ownership",
  200|             "entry/SL/TP/order intents",
  201|             "EngineRunner fusion scores as market state",
  202|             "economic expectancy / PnL",
  203|             "session admission decisions (HOW)",
  204|             "thresholds themselves (HOW lives in interpretation config)",
  205|             "SUPERSEDED vector slots as authority (ema_spread/momentum_score are historical 38-dim, not MSIP authority)",
  206|         ],
  207|         "versioning_rules": {
  208|             "schema_version_bump": "breaking dimension remove/rename/type change",
  209|             "additive_dimension": "minor bump allowed if null-safe for old readers",
  210|             "config_version": "independent of schema_version; recorded in provenance",
  211|         },
  212|         "canonical_feature_context": {
  213|             "canonical_feature_dim": 38,
  214|             "schema_hash": SCHEMA_HASH,
  215|             "feature_order_hash": FEATURE_ORDER_HASH,
  216|             "note": "MSIP prefers pipeline-emitted governed features; does not require CRT to consume all 38",
  217|         },
  218|     }
  219|     w("MARKET_STATE_VECTOR_SCHEMA_V1.json", msv_schema)
  220|     w("MARKET_STATE_VECTOR_SCHEMA_V1.md", _schema_md(msv_schema))
  221| 
  222|     # ── DIMENSION AUTHORITY MATRIX ──
  223|     dim_auth = {
  224|         "schema_id": "MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1",
  225|         "generated_at_utc": STAMP,
  226|         "rows": [],
  227|     }
  228|     for d in dimensions:
  229|         for feat in d.get("what_feed_candidates") or ["(none)"]:
  230|             in38 = feat in CANONICAL_FEATURES
  231|             parity = d.get("parity_gate")
  232|             dim_auth["rows"].append(
  233|                 {
  234|                     "dimension_id": d["dimension_id"],
  235|                     "dimension_name": d["name"],
  236|                     "what_quantity": feat,
  237|                     "in_canonical_38": in38,
  238|                     "fm_id_hint": _fm_hint(feat),
  239|                     "producer_authority": "FeaturePipeline / registry" if feat != "(none)" else "CRT observation optional",
  240|                     "shadow_binding": "READ_ONLY_FROM_FEATURE_SURFACE",
  241|                     "crt_local_duplicate": feat in {
  242|                         "body_ratio", "wick_size", "atr", "ema_fast", "ema_slow",
  243|                     },
  244|                     "parity_audit_required_before_deprecating_crt_local": bool(
  245|                         parity and feat in {"body_ratio", "wick_size", "atr", "ema_fast", "ema_slow"}
  246|                     ),
  247|                     "how_policy_allowed": "interpretation bands/labels only; not dimension raw identity",
  248|                     "must_not_include": d.get("not_in_vector"),
  249|                 }
  250|             )
  251|     w("MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1.json", dim_auth)
  252|     w("MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1.md", _dim_auth_md(dim_auth))
  253| 
  254|     # ── INTERPRETATION CONFIG SCHEMA ──
  255|     interp = {
  256|         "schema_id": "INTERPRETATION_CONFIG_SCHEMA_V1",
  257|         "generated_at_utc": STAMP,
  258|         "config_section_name": "msip_shadow",
  259|         "load_policy": "strict _require when section present; absent section = shadow disabled",
  260|         "dynamic_loading": {
  261|             "allowed": True,
  262|             "semantics": "reload interpretation config between runs only unless explicit hot-reload plan; no silent mid-bar mutation",
  263|             "not_authorized_now": "hot-reload implementation code",
  264|         },
  265|         "fields": {
  266|             "enabled": {"type": "bool", "default_when_absent": False, "class": "HOW"},
  267|             "schema_version_required": {"type": "string", "example": "1.0.0"},
  268|             "dimensions": {
  269|                 "type": "object",
  270|                 "per_dimension": {
  271|                     "enabled": "bool",
  272|                     "source_features": "list[str] subset of WHAT feeds",
  273|                     "label_bands": "optional ordered thresholds for categorical labels ONLY (HOW)",
  274|                     "instrument_overrides": "optional map instrument → band overrides",
  275|                     "timeframe_overrides": "optional map timeframe → band overrides",
  276|                 },
  277|             },
  278|             "comparison": {
  279|                 "emit_disagreement_events": "bool default true",
  280|                 "crt_phase_observation_enabled": "bool default true",
  281|             },
  282|             "output": {
  283|                 "path_template": "results/msip_shadow/{run_id}/market_state.jsonl",
  284|                 "include_provenance": "bool default true",
  285|             },
  286|         },
  287|         "validation_rules": [
  288|             "enabled true requires non-empty dimensions with at least one enabled",
  289|             "source_features must exist in FeaturePipeline / CANONICAL or registered non-vector WHAT",
  290|             "label_bands must be monotonic finite",
  291|             "no field may authorize CRT mutation",
  292|             "no field may set trade thresholds for CRTConfig",
  293|         ],
  294|         "ownership": {
  295|             "WHAT": "ontology + feature_pipeline + formula_registry",
  296|             "HOW": "msip_shadow config section only",
  297|             "WHO": "shadow emitter / research consumers — not CRTEngine until BEHAVIOR_CHANGE_AUTHORIZED migration",
  298|         },
  299|         "explicitly_out_of_scope": [
  300|             "CRTConfig body_ratio_min / retest_* / TTL knobs",
  301|             "concurrent candidate policy",
  302|             "EngineRunner fusion weights",
  303|         ],
  304|     }
  305|     w("INTERPRETATION_CONFIG_SCHEMA_V1.json", interp)
  306|     w("INTERPRETATION_CONFIG_SCHEMA_V1.md", _interp_md(interp))
  307| 
  308|     # ── SHADOW RUNTIME BINDING ──
  309|     binding = {
  310|         "schema_id": "SHADOW_RUNTIME_BINDING_SPEC_V1",
  311|         "generated_at_utc": STAMP,
  312|         "execution_model": {
  313|             "stream": "same OHLCV candle stream as backtest/live",
  314|             "order": [
  315|                 "1. Load OHLCV bar",
  316|                 "2. FeaturePipeline already-built series lookup OR incremental if live (design allows either; must be PIT)",
  317|                 "3. Optionally run CRT process_candle for comparison observation only",
  318|                 "4. Compute MarketStateVector from feature surface + interpretation config",
  319|                 "5. Emit vector + provenance",
  320|                 "6. Optionally record disagreement vs CRT observations",
  321|             ],
  322|             "hard_invariants": [
  323|                 "shadow_flags.affects_crt == false always",
  324|                 "shadow_flags.affects_execution == false always",
  325|                 "shadow must not call StateMachine.try_* or mutate EngineState",
  326|                 "shadow must not open/close trades",
  327|                 "shadow must not write production ACTIVE_VERSION configs",
  328|             ],
  329|         },
  330|         "inputs": {
  331|             "feature_surface": "FeaturePipeline vectors / columns (authoritative WHAT for MSIP)",
  332|             "crt_observation": "optional read-only snapshot of CRT state name after process_candle",
  333|             "interpretation_config": "msip_shadow section",
  334|         },
  335|         "outputs": {
  336|             "market_state_jsonl": "one object per bar",
  337|             "disagreement_jsonl": "optional",
  338|             "run_manifest": "hashes of config, schema, corpus, commit",
  339|         },
  340|         "co_run_with_crt": {
  341|             "allowed": True,
  342|             "purpose": "comparison only",
  343|             "crt_remains_authoritative_for": "opportunity lifecycle and trades",
  344|         },
  345|         "not_authorized": [
  346|             "MarketStateVector class implementation in this design task",
  347|             "dynamic loader coding",
  348|             "CRT consumer migration",
  349|             "threshold selection for CRTConfig",
  350|         ],
  351|     }
  352|     w("SHADOW_RUNTIME_BINDING_SPEC_V1.json", binding)
  353|     w("SHADOW_RUNTIME_BINDING_SPEC_V1.md", _binding_md(binding))
  354| 
  355|     # ── PROVENANCE ──
  356|     prov = {
  357|         "schema_id": "SHADOW_PROVENANCE_CONTRACT_V1",
  358|         "generated_at_utc": STAMP,
  359|         "required_fields_per_bar": {
  360|             "schema_version": "MARKET_STATE_VECTOR_SCHEMA_V1 version",
  361|             "config_id": "hash or version of msip_shadow config",
  362|             "repository_commit": "git sha when known",
  363|             "corpus_path": "if batch",
  364|             "corpus_sha256": "if batch",
  365|             "feature_schema_hash": SCHEMA_HASH,
  366|             "feature_order_hash": FEATURE_ORDER_HASH,
  367|             "dimension_sources": "map dimension_id → list of {feature, fm_id?, value_hash_or_value}",
  368|             "parity_audit_refs": "list of audit artifact IDs used",
  369|             "crt_observation": "optional {crt_state, bar_index}",
  370|         },
  371|         "completeness_rule": "provenance incomplete ⇒ bar status PARTIAL; cannot promote to any authority",
  372|         "retention": "append-only JSONL; no rewrite of historical shadow runs",
  373|     }
  374|     w("SHADOW_PROVENANCE_CONTRACT_V1.json", prov)
  375|     w("SHADOW_PROVENANCE_CONTRACT_V1.md", _json_md("Shadow Provenance Contract V1", prov))
  376| 
  377|     # ── CRT LOCAL MATH PARITY AUDIT PLAN ──
  378|     parity = {
  379|         "schema_id": "CRT_LOCAL_MATH_PARITY_AUDIT_V1",
  380|         "generated_at_utc": STAMP,
  381|         "status": "PLAN_FROZEN_NOT_EXECUTED",
  382|         "task_class_when_executed": "OBSERVATION_ONLY",
  383|         "purpose": (
  384|             "Before any deprecation of CRT-local market math or BIND_TO_CANONICAL_FEATURE migration, "
  385|             "prove identity/parity of CRT-local quantities vs governed FeaturePipeline / formula_registry."
  386|         ),
  387|         "targets": [
  388|             {
  389|                 "quantity": "body_ratio",
  390|                 "crt_source": "Candle.body_ratio property",
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_msip_shadow_design_contract_v1:_design_contract_md  scripts/governance/build_msip_shadow_design_contract_v1.py:714  `def _design_contract_md(schema: dict, binding: dict, gates: dict) -> str:`
- scripts.governance.build_msip_shadow_design_contract_v1:sha256_file  scripts/governance/build_msip_shadow_design_contract_v1.py:23  `def sha256_file(p: Path) -> str:`
TRIVIAL (omitted, <= 4 lines): _json_md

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


============================== PACKET D-0284#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0284#2/2 (tier D) - root scripts.governance.build_msip_shadow_design_contract_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> w -> _schema_md -> _fm_hint -> _dim_auth_md -> _interp_md -> _binding_md -> _json_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_msip_shadow_design_contract_v1:main  (scripts/governance/build_msip_shadow_design_contract_v1.py:41-632)  [WINDOW 361-632 of a 592-line function: names defined above line 361 are out of view - list them under Need to see, do not guess]
   41| def main() -> int:
   42|     from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, FEATURE_ORDER_HASH
   43| 
   44|     # ── MARKET_STATE_VECTOR_SCHEMA_V1 ──
   45|     dimensions = [
   46|         {
   47|             "dimension_id": "MSD-STRUCTURE",
  ...
  361|             "config_id": "hash or version of msip_shadow config",
  362|             "repository_commit": "git sha when known",
  363|             "corpus_path": "if batch",
  364|             "corpus_sha256": "if batch",
  365|             "feature_schema_hash": SCHEMA_HASH,
  366|             "feature_order_hash": FEATURE_ORDER_HASH,
  367|             "dimension_sources": "map dimension_id → list of {feature, fm_id?, value_hash_or_value}",
  368|             "parity_audit_refs": "list of audit artifact IDs used",
  369|             "crt_observation": "optional {crt_state, bar_index}",
  370|         },
  371|         "completeness_rule": "provenance incomplete ⇒ bar status PARTIAL; cannot promote to any authority",
  372|         "retention": "append-only JSONL; no rewrite of historical shadow runs",
  373|     }
  374|     w("SHADOW_PROVENANCE_CONTRACT_V1.json", prov)
  375|     w("SHADOW_PROVENANCE_CONTRACT_V1.md", _json_md("Shadow Provenance Contract V1", prov))
  376| 
  377|     # ── CRT LOCAL MATH PARITY AUDIT PLAN ──
  378|     parity = {
  379|         "schema_id": "CRT_LOCAL_MATH_PARITY_AUDIT_V1",
  380|         "generated_at_utc": STAMP,
  381|         "status": "PLAN_FROZEN_NOT_EXECUTED",
  382|         "task_class_when_executed": "OBSERVATION_ONLY",
  383|         "purpose": (
  384|             "Before any deprecation of CRT-local market math or BIND_TO_CANONICAL_FEATURE migration, "
  385|             "prove identity/parity of CRT-local quantities vs governed FeaturePipeline / formula_registry."
  386|         ),
  387|         "targets": [
  388|             {
  389|                 "quantity": "body_ratio",
  390|                 "crt_source": "Candle.body_ratio property",
  391|                 "governed_source": "FM-010 / pipeline body_ratio",
  392|                 "pass_criterion": "max abs err ≤ 1e-9 on finite bars of frozen XAUUSD Phase-1 corpus sample",
  393|                 "blocks_migration": True,
  394|             },
  395|             {
  396|                 "quantity": "wick_size",
  397|                 "crt_source": "Candle.wick_size",
  398|                 "governed_source": "FM-002 / pipeline wick_size",
  399|                 "pass_criterion": "exact high-low identity",
  400|                 "blocks_migration": True,
  401|             },
  402|             {
  403|                 "quantity": "atr",
  404|                 "crt_source": "RangeDetector.compute_atr (absolute? period atr_period)",
  405|                 "governed_source": "FM-041 pipeline atr (close-relative documented)",
  406|                 "pass_criterion": "document scale relationship; FAIL if assumed equal without transform proof",
  407|                 "blocks_migration": True,
  408|                 "note": "Likely TRANSFORM not EXACT — must not bind as identical without transform registry",
  409|             },
  410|             {
  411|                 "quantity": "ema_fast / ema_slow",
  412|                 "crt_source": "EngineState.update_emas",
  413|                 "governed_source": "FM-043 / FM-044 pipeline",
  414|                 "pass_criterion": "span/adjust parity proof or registered transform",
  415|                 "blocks_migration": True,
  416|             },
  417|         ],
  418|         "not_in_audit": [
  419|             "active_range / sweep_event / displacement_candle (private lifecycle)",
  420|             "thresholds (HOW)",
  421|         ],
  422|         "outputs_when_run": [
  423|             "parity report JSON with per-quantity PASS/FAIL/TRANSFORM",
  424|             "no production CRT change",
  425|         ],
  426|         "authorization": "measurement only; does not authorize CRT consumer migration",
  427|     }
  428|     w("CRT_LOCAL_MATH_PARITY_AUDIT_V1.json", parity)
  429|     w("CRT_LOCAL_MATH_PARITY_AUDIT_V1.md", _json_md("CRT Local Math Parity Audit V1 (plan)", parity))
  430| 
  431|     # ── COMPARISON AND DISAGREEMENT ──
  432|     compare = {
  433|         "schema_id": "SHADOW_COMPARISON_AND_DISAGREEMENT_SPEC_V1",
  434|         "generated_at_utc": STAMP,
  435|         "purpose": "Define what evidence permits later A/B/consumer-migration decisions",
  436|         "comparison_unit": "bar (timestamp, symbol, timeframe)",
  437|         "metrics": [
  438|             {
  439|                 "id": "COV-01",
  440|                 "name": "shadow_emission_coverage",
  441|                 "definition": "fraction of bars with COMPLETE provenance MarketStateVector",
  442|                 "gate_for_next": "≥ 0.99 on declared population after warmup",
  443|             },
  444|             {
  445|                 "id": "DET-01",
  446|                 "name": "determinism",
  447|                 "definition": "byte-identical shadow JSONL on same inputs/config/commit",
  448|                 "gate_for_next": "PASS two-run equality",
  449|             },
  450|             {
  451|                 "id": "PROV-01",
  452|                 "name": "provenance_completeness",
  453|                 "definition": "required provenance fields present",
  454|                 "gate_for_next": "100% COMPLETE or explicit PARTIAL taxonomy",
  455|             },
  456|             {
  457|                 "id": "CMP-01",
  458|                 "name": "crt_state_join_rate",
  459|                 "definition": "fraction of bars with crt_phase_observation when co-running",
  460|                 "gate_for_next": "≥ 0.99 when CRT co-run enabled",
  461|             },
  462|             {
  463|                 "id": "DIS-01",
  464|                 "name": "disagreement_rate_by_taxonomy",
  465|                 "definition": "counts of disagreement classes below",
  466|                 "gate_for_next": "reported; no automatic fail threshold (architecture not trade-count)",
  467|             },
  468|         ],
  469|         "disagreement_taxonomy": [
  470|             {
  471|                 "class": "D-OBS-ABSENT",
  472|                 "meaning": "shadow dimension null while CRT used related local math",
  473|             },
  474|             {
  475|                 "class": "D-SCALE-MISMATCH",
  476|                 "meaning": "parity audit TRANSFORM not applied; values disagree in scale",
  477|             },
  478|             {
  479|                 "class": "D-LABEL-POLICY",
  480|                 "meaning": "HOW label bands differ from CRT threshold decisions (expected; not a bug)",
  481|             },
  482|             {
  483|                 "class": "D-STRUCTURE-VS-SWEEP",
  484|                 "meaning": "pipeline liquidity_sweep vs CRT detect_sweep geometry diverge",
  485|             },
  486|             {
  487|                 "class": "D-SESSION-ENCODING",
  488|                 "meaning": "canonical session vs CRT session policy path diverge",
  489|             },
  490|             {
  491|                 "class": "D-LIFECYCLE-ONLY",
  492|                 "meaning": "CRT private lifecycle event with no continuous-state analogue (expected)",
  493|             },
  494|         ],
  495|         "market_regime_coverage": {
  496|             "requirement": "document coverage across high/low vol regimes and sessions on frozen corpus",
  497|             "not_required_for_design_freeze": "full multi-year multi-instrument before design contract",
  498|             "required_before_consumer_migration": True,
  499|         },
  500|         "criteria_for_later_options": {
  501|             "A_policy_research": "shadow coverage+determinism PASS; then instrument-specific HOW experiments EXPLORATORY",
  502|             "B_concurrent_candidates": "evidence that single-candidate suppression is binding after continuous-state measurement exists",
  503|             "CRT_consumer_migration": "parity audits PASS; BEHAVIOR_CHANGE_AUTHORIZED plan; shadow comparison shows stable intended coupling; CRT reopen conditions evaluated if lifecycle changes",
  504|         },
  505|     }
  506|     w("SHADOW_COMPARISON_AND_DISAGREEMENT_SPEC_V1.json", compare)
  507|     w("SHADOW_COMPARISON_AND_DISAGREEMENT_SPEC_V1.md", _json_md("Shadow Comparison & Disagreement Spec V1", compare))
  508| 
  509|     # ── PROMOTION GATES ──
  510|     gates = {
  511|         "schema_id": "MSIP_SHADOW_PROMOTION_GATES_V1",
  512|         "generated_at_utc": STAMP,
  513|         "note": "These gates promote *design readiness* and *shadow run quality*, not production CRT authority",
  514|         "gates": [
  515|             {
  516|                 "id": "G-DESIGN-01",
  517|                 "name": "design_contract_frozen",
  518|                 "criterion": "This package manifest complete and owner-accepted",
  519|                 "status": "PENDING_OWNER_ACCEPTANCE",
  520|             },
  521|             {
  522|                 "id": "G-IMPL-01",
  523|                 "name": "implementation_may_start",
  524|                 "criterion": "All design artifacts agree; TASK_CLASS for coding declared; still shadow-only",
  525|                 "status": "NOT_PASSED",
  526|                 "blocks": "MarketStateVector class coding",
  527|             },
  528|             {
  529|                 "id": "G-SHADOW-01",
  530|                 "name": "shadow_run_quality",
  531|                 "criterion": "COV-01, DET-01, PROV-01 PASS on declared population",
  532|                 "status": "NOT_PASSED",
  533|             },
  534|             {
  535|                 "id": "G-PARITY-01",
  536|                 "name": "crt_local_math_parity",
  537|                 "criterion": "CRT_LOCAL_MATH_PARITY_AUDIT_V1 executed with PASS/TRANSFORM registry",
  538|                 "status": "NOT_PASSED",
  539|                 "blocks": "deprecating CRT-local market math",
  540|             },
  541|             {
  542|                 "id": "G-MIG-01",
  543|                 "name": "crt_consumer_migration",
  544|                 "criterion": "BEHAVIOR_CHANGE_AUTHORIZED plan + comparison evidence + reopen if needed",
  545|                 "status": "NOT_PASSED",
  546|                 "blocks": "CRT cutover",
  547|             },
  548|         ],
  549|         "explicit_non_gates": [
  550|             "trade count increase",
  551|             "historical baseline hash equality",
  552|             "economic expectancy",
  553|         ],
  554|     }
  555|     w("MSIP_SHADOW_PROMOTION_GATES_V1.json", gates)
  556|     w("MSIP_SHADOW_PROMOTION_GATES_V1.md", _json_md("MSIP Shadow Promotion Gates V1", gates))
  557| 
  558|     # ── DESIGN CONTRACT (umbrella) ──
  559|     contract = _design_contract_md(msv_schema, binding, gates)
  560|     w("MSIP_SHADOW_DESIGN_CONTRACT_V1.md", contract)
  561|     # also root governance pointer
  562|     (ROOT / "docs/governance/MSIP_SHADOW_DESIGN_CONTRACT_V1.md").write_text(
  563|         contract, encoding="utf-8"
  564|     )
  565| 
  566|     # ── Owner acceptance stub ──
  567|     accept = {
  568|         "schema_id": "OWNER_ACCEPTANCE_DECISION_C_AND_SHADOW_DESIGN",
  569|         "generated_at_utc": STAMP,
  570|         "architecture_decision": "C",
  571|         "architecture_decision_status": "PENDING_OWNER_ACCEPTANCE",
  572|         "d_wording_correction": (
  573|             "D requires explicit CRT-boundary reopen authority and is unsupported by current evidence; "
  574|             "CLOSED does not make replacement permanently impossible"
  575|         ),
  576|         "shadow_design_status": "FROZEN_PENDING_OWNER_ACCEPTANCE",
  577|         "implementation_authorized": False,
  578|         "threshold_selection_authorized": False,
  579|         "crt_migration_authorized": False,
  580|     }
  581|     w("OWNER_ACCEPTANCE_STUB_V1.json", accept)
  582| 
  583|     # ── README ──
  584|     w(
  585|         "README.md",
  586|         f"""# MSIP Shadow Continuous State Layer Design V1
  587| 
  588| **Status:** FROZEN design package (pending owner acceptance)  
  589| **Generated:** {STAMP}  
  590| **Architecture:** Decision **C** (continuous market-state observation separate from CRT lifecycle)  
  591| **Task class:** OBSERVATION_ONLY  
  592| 
  593| ## Do not implement yet
  594| 
  595| No `MarketStateVector` class, no dynamic loader coding, no CRT migration, no threshold selection
  596| until owner acceptance and **G-IMPL-01**.
  597| 
  598| ## Artifacts
  599| 
  600| See `PACKAGE_MANIFEST.json`.
  601| 
  602| ## Related
  603| 
  604| - Architecture decision: `docs/governance/crt_architecture_adjudication_v1/`
  605| - Behavior policy: `docs/governance/TASK_CLASSIFICATION_BEHAVIOR_POLICY.md`
  606| """,
  607|     )
  608| 
  609|     # manifest
  610|     files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name != "PACKAGE_MANIFEST.json")
  611|     file_list = []
  612|     agg = hashlib.sha256()
  613|     for p in files:
  614|         rel = str(p.relative_to(PKG)).replace("\\", "/")
  615|         h = sha256_file(p)
  616|         file_list.append({"path": rel, "sha256": h, "bytes": p.stat().st_size})
  617|         agg.update(f"{h}  {rel}\n".encode())
  618|     manifest = {
  619|         "_doc": "MSIP_SHADOW_CONTINUOUS_STATE_LAYER_DESIGN_V1 frozen package",
  620|         "generated_at_utc": STAMP,
  621|         "package_path": "docs/governance/msip_shadow_design_v1",
  622|         "architecture_decision": "C",
  623|         "implementation_authorized": False,
  624|         "threshold_selection_authorized": False,
  625|         "files": file_list,
  626|         "package_aggregate_sha256": agg.hexdigest(),
  627|     }
  628|     (PKG / "PACKAGE_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
  629|     print("PACKAGE", PKG)
  630|     print("AGGREGATE", manifest["package_aggregate_sha256"])
  631|     print("FILES", len(file_list))
  632|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_msip_shadow_design_contract_v1:_design_contract_md  scripts/governance/build_msip_shadow_design_contract_v1.py:714  `def _design_contract_md(schema: dict, binding: dict, gates: dict) -> str:`
- scripts.governance.build_msip_shadow_design_contract_v1:sha256_file  scripts/governance/build_msip_shadow_design_contract_v1.py:23  `def sha256_file(p: Path) -> str:`
TRIVIAL (omitted, <= 4 lines): _json_md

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


============================== PACKET D-0285 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0285 (tier D) - root scripts.governance.build_msip_shadow_design_contract_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _design_contract_md -> sha256_file [i]
- Called from: scripts.governance.build_msip_shadow_design_contract_v1:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_msip_shadow_design_contract_v1:_design_contract_md  (scripts/governance/build_msip_shadow_design_contract_v1.py:714-832)
  714| def _design_contract_md(schema: dict, binding: dict, gates: dict) -> str:
  715|     return f"""# MSIP Shadow Design Contract V1
  716| 
  717| **Status:** FROZEN design package — **PENDING_OWNER_ACCEPTANCE**  
  718| **Generated:** {STAMP}  
  719| **Architecture decision:** **C** — continuous market-state observation separate from CRT opportunity lifecycle  
  720| **Task class:** OBSERVATION_ONLY  
  721| 
  722| ---
  723| 
  724| ## 1. Purpose
  725| 
  726| Define the **executable contract** for the next phase  
  727| `MSIP_SHADOW_CONTINUOUS_STATE_LAYER_DESIGN` **before any implementation**.
  728| 
  729| This contract answers five questions:
  730| 
  731| 1. What is MarketStateVector?  
  732| 2. Which governed WHAT quantities feed each dimension?  
  733| 3. What belongs to HOW?  
  734| 4. How does shadow execution work?  
  735| 5. What evidence permits the next decision (A / B / CRT migration)?
  736| 
  737| ---
  738| 
  739| ## 2. Non-goals (hard)
  740| 
  741| - No `MarketStateVector` class coding until **G-IMPL-01**  
  742| - No dynamic-loader coding  
  743| - No CRT migration / cutover  
  744| - No threshold selection for CRTConfig  
  745| - No concurrent-candidate implementation  
  746| - No trade-count optimization as success metric  
  747| - No restoration of historical baseline hash golden equality  
  748| 
  749| ---
  750| 
  751| ## 3. MarketStateVector (summary)
  752| 
  753| See `MARKET_STATE_VECTOR_SCHEMA_V1.json`.
  754| 
  755| Dimensions: structure, liquidity, volatility, session, trend, candle_quality, optional crt_phase_observation (read-only).
  756| 
  757| **Must not include:** CRT private lifecycle memory, orders, fusion scores, economic metrics, HOW thresholds as identity.
  758| 
  759| ---
  760| 
  761| ## 4. WHAT feeds
  762| 
  763| See `MARKET_STATE_DIMENSION_AUTHORITY_MATRIX_V1.json`.
  764| 
  765| Primary producer: **FeaturePipeline / formula registry**.  
  766| CRT-local ATR/EMA/body_ratio/wick: **parity audit required** before deprecating CRT-local use (`CRT_LOCAL_MATH_PARITY_AUDIT_V1`).
  767| 
  768| ---
  769| 
  770| ## 5. HOW
  771| 
  772| See `INTERPRETATION_CONFIG_SCHEMA_V1.json` (`msip_shadow` section).
  773| 
  774| HOW = bands, enables, instrument/timeframe overrides, comparison flags.  
  775| HOW must not mutate CRT lifecycle or production admission.
  776| 
  777| ---
  778| 
  779| ## 6. Shadow execution
  780| 
  781| See `SHADOW_RUNTIME_BINDING_SPEC_V1.json`.
  782| 
  783| Hard invariant: **shadow cannot affect CRT state, events, trades, or execution**.
  784| 
  785| Provenance: `SHADOW_PROVENANCE_CONTRACT_V1.json`.
  786| 
  787| ---
  788| 
  789| ## 7. Comparison evidence for later decisions
  790| 
  791| See `SHADOW_COMPARISON_AND_DISAGREEMENT_SPEC_V1.json`.
  792| 
  793| Later **A** (policy research), **B** (concurrent candidates), or CRT consumer migration each have explicit criteria — none are automatic.
  794| 
  795| ---
  796| 
  797| ## 8. Promotion gates
  798| 
  799| See `MSIP_SHADOW_PROMOTION_GATES_V1.json`.
  800| 
  801| | Gate | Blocks |
  802| |---|---|
  803| | G-DESIGN-01 | Proceeding without owner acceptance |
  804| | G-IMPL-01 | Coding MarketStateVector |
  805| | G-SHADOW-01 | Claiming shadow quality |
  806| | G-PARITY-01 | Deprecating CRT-local math |
  807| | G-MIG-01 | CRT consumer cutover |
  808| 
  809| ---
  810| 
  811| ## 9. Option D wording (architecture package correction)
  812| 
  813| **D requires explicit CRT-boundary reopen authority and is unsupported by current evidence.**  
  814| CLOSED does **not** make replacement permanently impossible; it makes D unauthorized until reopen conditions and new evidence.
  815| 
  816| ---
  817| 
  818| ## 10. Project state
  819| 
  820| ```text
  821| ARCHITECTURE QUESTION → DECIDED (C)
  822| CURRENT CRT → remains authoritative opportunity lifecycle
  823| NEXT PHASE → MSIP_SHADOW design (this package)
  824| IMPLEMENTATION → NOT YET AUTHORIZED
  825| ```
  826| 
  827| ---
  828| 
  829| ## 11. Authority
  830| 
  831| Design freeze only. Grants no production authority, no economic claims, no CRT reopen.
  832| """

### scripts.governance.build_msip_shadow_design_contract_v1:sha256_file  (scripts/governance/build_msip_shadow_design_contract_v1.py:23-28)
   23| def sha256_file(p: Path) -> str:
   24|     h = hashlib.sha256()
   25|     with p.open("rb") as f:
   26|         for chunk in iter(lambda: f.read(1 << 20), b""):
   27|             h.update(chunk)
   28|     return h.hexdigest()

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


============================== PACKET D-0286 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0286 (tier D) - root scripts.governance.construction_protocol:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> validate_impact -> _load_contracts -> validate_completion -> _changed_files -> _git -> _repo_state_hash -> _run_pytest
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.construction_protocol:main  (scripts/governance/construction_protocol.py:227-255)
  227| def main() -> int:
  228|     ap = argparse.ArgumentParser(description="Gate-6 construction-protocol validator")
  229|     sub = ap.add_subparsers(dest="cmd", required=True)
  230|     p1 = sub.add_parser("validate-impact"); p1.add_argument("manifest")
  231|     p2 = sub.add_parser("validate-completion"); p2.add_argument("manifest")
  232|     p2.add_argument("--no-run", action="store_true", help="skip check execution (schema/diff only)")
  233|     sub.add_parser("check")
  234|     args = ap.parse_args()
  235| 
  236|     if args.cmd == "validate-impact":
  237|         ok, problems = validate_impact(Path(args.manifest))
  238|         print("IMPACT:", "APPROVED" if ok else "BLOCKED")
  239|         for p in problems:
  240|             print("  -", p)
  241|         return 0 if ok else 1
  242|     if args.cmd == "validate-completion":
  243|         ok, problems, detail = validate_completion(Path(args.manifest), run_checks=not args.no_run)
  244|         print("COMPLETION:", "COMPLETE" if ok else "BLOCKED")
  245|         for p in problems:
  246|             print("  -", p)
  247|         print("repo_state:", detail.get("repo_state_hash_now"))
  248|         return 0 if ok else 1
  249|     if args.cmd == "check":
  250|         ok, tail = _run_pytest(list(CONSTRUCTION_FLOOR))
  251|         print("CONSTRUCTION FLOOR:", "GREEN" if ok else "RED")
  252|         print(tail)
  253|         print("as-of", datetime.now(timezone.utc).isoformat(), "repo:", _repo_state_hash())
  254|         return 0 if ok else 1
  255|     return 2

### scripts.governance.construction_protocol:validate_impact  (scripts/governance/construction_protocol.py:96-127)
   96| def validate_impact(manifest_path: Path) -> tuple[bool, list[str]]:
   97|     problems: list[str] = []
   98|     try:
   99|         m = json.loads(manifest_path.read_text(encoding="utf-8"))
  100|     except Exception as e:  # noqa: BLE001
  101|         return False, [f"unreadable manifest: {e}"]
  102|     contracts = _load_contracts()["change_classes"]
  103| 
  104|     for field in _IMPACT_MANDATORY:
  105|         if field not in m:
  106|             problems.append(f"missing mandatory field: {field}")
  107|     for field, val in m.items():
  108|         if isinstance(val, str) and val.strip().upper() == "UNKNOWN" and field != "unknowns":
  109|             problems.append(f"BLOCKED: mandatory field '{field}' is UNKNOWN — resolve before implementation")
  110|     for u in m.get("unknowns", []) or []:
  111|         blocking = u.get("blocking", True) if isinstance(u, dict) else True
  112|         if blocking:
  113|             problems.append(f"BLOCKED: unresolved blocking unknown: {u}")
  114| 
  115|     classes = m.get("change_classes", []) or []
  116|     if not classes:
  117|         problems.append("no change_classes declared")
  118|     for c in classes:
  119|         if c not in contracts:
  120|             problems.append(f"unknown change class: {c}")
  121|     # the manifest must acknowledge every required check of its classes
  122|     required = {chk for c in classes if c in contracts for chk in contracts[c]["required_checks"]}
  123|     acked = set(m.get("required_checks_ack", []) or [])
  124|     missing = required - acked
  125|     if missing:
  126|         problems.append(f"required checks not acknowledged: {sorted(missing)}")
  127|     return not problems, problems

### scripts.governance.construction_protocol:validate_completion  (scripts/governance/construction_protocol.py:130-208)
  130| def validate_completion(manifest_path: Path, run_checks: bool = True) -> tuple[bool, list[str], dict]:
  131|     problems: list[str] = []
  132|     detail: dict = {}
  133|     try:
  134|         m = json.loads(manifest_path.read_text(encoding="utf-8"))
  135|     except Exception as e:  # noqa: BLE001
  136|         return False, [f"unreadable manifest: {e}"], {}
  137|     contracts = _load_contracts()["change_classes"]
  138| 
  139|     for field in _COMPLETION_MANDATORY:
  140|         if field not in m:
  141|             problems.append(f"missing mandatory field: {field}")
  142| 
  143|     # 1. declared vs actual surfaces — undeclared governed changes = FAIL
  144|     declared = {p.replace("\\", "/") for p in (m.get("declared_files") or [])}
  145|     actual = set(_changed_files())
  146|     manifest_rel = str(manifest_path.resolve().relative_to(_ROOT)).replace("\\", "/") \
  147|         if manifest_path.resolve().is_relative_to(_ROOT) else None
  148|     undeclared = {
  149|         f for f in (actual - declared)
  150|         if f != manifest_rel
  151|         and any(f.startswith(p) for p in GOVERNED_SURFACE_PREFIXES)
  152|     }
  153|     detail["undeclared_changed_files"] = sorted(undeclared)
  154|     if undeclared:
  155|         problems.append(f"UNDECLARED governed surfaces changed: {sorted(undeclared)[:8]}")
  156| 
  157|     # 2. DOCUMENTATION_ONLY guard: no behavior surface may change
  158|     classes = m.get("change_classes", []) or []
  159|     if classes == ["DOCUMENTATION_ONLY"]:
  160|         behavior = [f for f in actual if any(f.startswith(p) for p in ("src/", "configs/", "models/"))]
  161|         if behavior:
  162|             problems.append(f"DOCUMENTATION_ONLY manifest but behavior surfaces changed: {behavior[:5]}")
  163| 
  164|     # 2b. SITS belt-and-suspenders: declared script paths require script-registry floor
  165|     # (SCRIPT_LIFECYCLE_CHANGE already lists the checks; this catches scripts declared under
  166|     # other classes without acknowledging the inventory floor.)
  167|     script_declared = [
  168|         f for f in declared
  169|         if f.endswith(".py")
  170|         and (
  171|             f.startswith("scripts/")
  172|             or ("/" not in f and not f.startswith("src/"))
  173|         )
  174|     ]
  175|     detail["script_declared"] = script_declared
  176|     if script_declared:
  177|         sits_floor = "tests/test_script_registry.py"
  178|         required_preview = {
  179|             chk for c in classes if c in contracts for chk in contracts[c]["required_checks"]
  180|         }
  181|         executed = set(m.get("checks_executed") or [])
  182|         if sits_floor not in required_preview and sits_floor not in executed:
  183|             problems.append(
  184|                 f"declared script path(s) {script_declared[:5]} require {sits_floor} "
  185|                 f"(use change class SCRIPT_LIFECYCLE_CHANGE or acknowledge the SITS floor)"
  186|             )
  187| 
  188|     # 3. repo-state binding: stale check results are impossible — we re-run here
  189|     current_hash = _repo_state_hash()
  190|     detail["repo_state_hash_now"] = current_hash
  191|     if m.get("repo_state_hash") not in ("PENDING", current_hash):
  192|         problems.append(
  193|             f"stale manifest: repo_state_hash {m.get('repo_state_hash')!r} != current {current_hash!r}"
  194|         )
  195| 
  196|     # 4. execute the required checks (never log-trusted)
  197|     required = sorted({chk for c in classes if c in contracts for chk in contracts[c]["required_checks"]})
  198|     detail["required_checks"] = required
  199|     if run_checks:
  200|         pytest_targets = [c for c in required if c.startswith("tests/")]
  201|         ok, tail = _run_pytest(pytest_targets)
  202|         detail["checks_result"] = tail
  203|         if not ok:
  204|             problems.append(f"required checks FAILED: {tail}")
  205|     status_ok = (m.get("completion_status") == "COMPLETE")
  206|     if status_ok and problems:
  207|         problems.append("manifest claims COMPLETE but validation failed — status is mechanically DENIED")
  208|     return not problems, problems, detail

### scripts.governance.construction_protocol:_changed_files  (scripts/governance/construction_protocol.py:75-84)
   75| def _changed_files() -> list[str]:
   76|     out = _git(["status", "--porcelain"])
   77|     files = []
   78|     for line in out.splitlines():
   79|         if len(line) > 3:
   80|             p = line[3:].strip().strip('"').replace("\\", "/")
   81|             if " -> " in p:
   82|                 p = p.split(" -> ")[-1]
   83|             files.append(p)
   84|     return files

### scripts.governance.construction_protocol:_git  (scripts/governance/construction_protocol.py:58-64)
   58| def _git(args: list[str]) -> str:
   59|     # encoding pinned: git emits UTF-8; Windows text=True would decode cp1252 and a non-ASCII
   60|     # diff byte kills the reader thread (stdout=None). errors="replace" keeps the hash stable
   61|     # enough for state binding (same tree -> same replaced text -> same hash).
   62|     r = subprocess.run(["git", *args], cwd=_ROOT, capture_output=True,
   63|                        encoding="utf-8", errors="replace")
   64|     return r.stdout or ""

### scripts.governance.construction_protocol:_repo_state_hash  (scripts/governance/construction_protocol.py:67-72)
   67| def _repo_state_hash() -> str:
   68|     """HEAD hash + working-tree diff hash — binds check results to the exact repo state."""
   69|     head = _git(["rev-parse", "HEAD"]).strip()
   70|     diff = _git(["diff", "HEAD"])
   71|     import hashlib
   72|     return f"{head[:12]}+{hashlib.sha256(diff.encode('utf-8', 'ignore')).hexdigest()[:12]}"

### scripts.governance.construction_protocol:_run_pytest  (scripts/governance/construction_protocol.py:87-93)
   87| def _run_pytest(targets: list[str]) -> tuple[bool, str]:
   88|     if not targets:
   89|         return True, "no targets"
   90|     cmd = [sys.executable, "-m", "pytest", "-q", *targets]
   91|     r = subprocess.run(cmd, cwd=_ROOT, capture_output=True, text=True, timeout=1800)
   92|     tail = "\n".join((r.stdout or "").splitlines()[-3:])
   93|     return r.returncode == 0, tail
TRIVIAL (omitted, <= 4 lines): _load_contracts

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


============================== PACKET D-0287 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0287 (tier D) - root scripts.governance.coverage_dashboard:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _status -> render_markdown [i]
- Called from: scripts.governance.coverage_dashboard:compute_dashboard, scripts.governance.coverage_dashboard:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.coverage_dashboard:_status  (scripts/governance/coverage_dashboard.py:391-396)
  391| def _status(pct: float, green: float, yellow: float) -> str:
  392|     if pct >= green:
  393|         return "GREEN"
  394|     if pct >= yellow:
  395|         return "YELLOW"
  396|     return "RED"

### scripts.governance.coverage_dashboard:render_markdown  (scripts/governance/coverage_dashboard.py:399-510)
  399| def render_markdown(dash: dict[str, Any]) -> str:
  400|     dims = dash["dimensions"]
  401|     oa = dash["overall_answer"]
  402|     lines = [
  403|         "# Repository Semantic Coverage Dashboard",
  404|         "",
  405|         f"> **GENERATED** `{dash['generated_at_utc']}` by `scripts/governance/coverage_dashboard.py`  ",
  406|         f"> Universe: `{dash['universe']}` · Objects on disk: **{dash['total_objects']}**  ",
  407|         "> Authority: **advisory** — documentation / Semantic OS hygiene only (§6.5).",
  408|         "",
  409|         "## Overall answer",
  410|         "",
  411|         f"**Is the entire codebase covered?** → `{oa['verdict']}`",
  412|         "",
  413|         f"{oa['is_entire_codebase_covered']}",
  414|         "",
  415|         f"| Layer | Assessment |",
  416|         f"|---|---|",
  417|         f"| Documentation (Book + Encyclopedia) | **{oa['documentation_layer']}** |",
  418|         f"| Semantic OS (Concept/Boundary/Journey) | **{oa['semantic_layer']}** |",
  419|         "",
  420|         "### What this dashboard distinguishes",
  421|         "",
  422|         "| You can answer today | You cannot yet answer honestly |",
  423|         "|---|---|",
  424|         "| Is every package indexed in the Encyclopedia? | Is every executable behavior covered? |",
  425|         "| Is every chapter written? | Does every object have Concept + Boundary + Journey + Contract + Authority + Evidence? |",
  426|         "| Physical file documentation | End-to-end semantic coverage |",
  427|         "",
  428|         "## Dimension scores",
  429|         "",
  430|         "| Dimension | Metric | n | N | % | Status |",
  431|         "|---|---|---:|---:|---:|---|",
  432|     ]
  433|     order = [
  434|         "physical_coverage",
  435|         "book_coverage",
  436|         "semantic_coverage",
  437|         "boundary_coverage",
  438|         "journey_coverage",
  439|         "behavior_coverage",
  440|         "contract_coverage",
  441|         "authority_coverage",
  442|         "evidence_coverage",
  443|         "dependency_coverage",
  444|         "attribution_coverage",
  445|     ]
  446|     for key in order:
  447|         d = dims[key]
  448|         lines.append(
  449|             f"| **{key}** | {d['metric']} | {d['numerator']} | {d['denominator']} | "
  450|             f"{d['pct']}% | {d['status']} |"
  451|         )
  452|     lines += [
  453|         "",
  454|         "### Dimension notes",
  455|         "",
  456|     ]
  457|     for key in order:
  458|         d = dims[key]
  459|         lines.append(f"- **{key}** ({d['status']}): {d['note']}")
  460| 
  461|     base = dash["base_coverage_report"]
  462|     lines += [
  463|         "",
  464|         "## Base Semantic OS coverage_report (raw)",
  465|         "",
  466|         f"- total_objects: {base.get('total_objects')}",
  467|         f"- by_kind: `{json.dumps(base.get('by_kind', {}), sort_keys=True)}`",
  468|         f"- encyclopedia missing: {base.get('encyclopedia', {}).get('missing_count')}",
  469|         f"- module_attribution unattributed_owner_surface: "
  470|         f"{base.get('module_attribution', {}).get('unattributed_owner_surface')}",
  471|         f"- graph_dot absent/stale: {base.get('graph_dot', {}).get('absent_count')}",
  472|         f"- boundary_claimed: {base.get('boundary_claimed')}",
  473|         "",
  474|         "## Blocking gaps (RED)",
  475|         "",
  476|     ]
  477|     reds = oa.get("blocking_gaps") or []
  478|     if not reds:
  479|         lines.append("_None — all dimensions above RED floor._")
  480|     else:
  481|         for g in reds:
  482|             lines.append(f"- `{g}` — {dims[g]['pct']}% ({dims[g]['metric']})")
  483| 
  484|     lines += [
  485|         "",
  486|         "## Next actions (Semantic OS close-the-gap)",
  487|         "",
  488|     ]
  489|     for a in oa.get("next_actions") or []:
  490|         lines.append(f"1. {a}")
  491| 
  492|     lines += [
  493|         "",
  494|         "## Related sources",
  495|         "",
  496|         "| Source | Role |",
  497|         "|---|---|",
  498|         "| `src/governance/semantic_objects.py` | Disk universe + Object join + base `coverage_report()` |",
  499|         "| `docs/governance/semantic_os/{concepts,boundaries,journeys}.yaml` | Hand-authored semantic skeleton |",
  500|         "| `docs/book/encyclopedia/` | Documentation encyclopedia E0–E6 + E1b |",
  501|         "| `docs/book/encyclopedia/encyclopedia_rows.jsonl` | Enrichment twin (not denominator) |",
  502|         "| `scripts/governance/seed_semantic_os.py` | Compile YAML → data/semantic_os |",
  503|         "| `graph.dot` | Stale src-only corroboration — do not use as denominator |",
  504|         "",
  505|         "---",
  506|         "",
  507|         "_Regenerate: `python scripts/governance/coverage_dashboard.py`_",
  508|         "",
  509|     ]
  510|     return "\n".join(lines)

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


============================== PACKET D-0288 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0288 (tier D) - root scripts.governance.coverage_dashboard:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> compute_dashboard -> _has_contract -> _has_authority -> _has_evidence -> _has_dependency_edge -> _behavior_coverage -> _pct
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.coverage_dashboard:main  (scripts/governance/coverage_dashboard.py:513-550)
  513| def main() -> int:
  514|     ap = argparse.ArgumentParser(description=__doc__)
  515|     ap.add_argument("--universe", choices=("code", "all"), default="code")
  516|     ap.add_argument(
  517|         "--json-out",
  518|         type=Path,
  519|         default=_ROOT / "docs" / "governance" / "repository_coverage_dashboard.LATEST.json",
  520|     )
  521|     ap.add_argument(
  522|         "--md-out",
  523|         type=Path,
  524|         default=_ROOT / "docs" / "governance" / "REPOSITORY_COVERAGE_DASHBOARD.md",
  525|     )
  526|     ap.add_argument("--no-write", action="store_true")
  527|     args = ap.parse_args()
  528| 
  529|     dash = compute_dashboard(universe=args.universe)
  530|     md = render_markdown(dash)
  531| 
  532|     print(md[:2500])
  533|     print("\n... [truncated console preview] ...\n")
  534|     oa = dash["overall_answer"]
  535|     print(f"VERDICT: {oa['verdict']}")
  536|     print(f"total_objects={dash['total_objects']}")
  537|     for k, d in dash["dimensions"].items():
  538|         print(f"  {d['status']:6} {k:24} {d['pct']:5}%  ({d['numerator']}/{d['denominator']})")
  539| 
  540|     if not args.no_write:
  541|         args.json_out.parent.mkdir(parents=True, exist_ok=True)
  542|         args.json_out.write_text(
  543|             json.dumps(dash, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
  544|             encoding="utf-8",
  545|             newline="\n",
  546|         )
  547|         args.md_out.write_text(md, encoding="utf-8", newline="\n")
  548|         print(f"\nWROTE {args.json_out}")
  549|         print(f"WROTE {args.md_out}")
  550|     return 0

### scripts.governance.coverage_dashboard:compute_dashboard  (scripts/governance/coverage_dashboard.py:185-388)
  185| def compute_dashboard(universe: str = "code") -> dict[str, Any]:
  186|     objects = build_objects(universe=universe)
  187|     base = coverage_report(objects)
  188|     total = len(objects)
  189|     if total == 0:
  190|         raise SystemExit("zero objects discovered — abort")
  191| 
  192|     # Physical / book / encyclopedia
  193|     enc_present = sum(1 for o in objects if "encyclopedia" in (o.get("present_in") or []))
  194|     phase_set = sum(1 for o in objects if o.get("phase"))
  195|     book_status_set = sum(
  196|         1
  197|         for o in objects
  198|         if o.get("book_status") and o.get("book_status") not in {"UNKNOWN", "N/A", None, ""}
  199|     )
  200| 
  201|     # Semantic OS joins
  202|     with_concept = sum(1 for o in objects if o.get("concepts"))
  203|     with_boundary = sum(1 for o in objects if o.get("owner_boundary"))
  204|     with_journey = sum(1 for o in objects if o.get("journey_steps"))
  205|     with_contract = sum(1 for o in objects if _has_contract(o))
  206|     with_authority = sum(1 for o in objects if _has_authority(o))
  207|     with_evidence = sum(1 for o in objects if _has_evidence(o))
  208|     with_dep = sum(1 for o in objects if _has_dependency_edge(o))
  209|     behavior = _behavior_coverage()
  210| 
  211|     # Attribution
  212|     src_mods = [o for o in objects if o["kind"] == "module"]
  213|     unattr = sum(
  214|         1
  215|         for o in src_mods
  216|         if (o.get("owner_surface") or "UNATTRIBUTED") == "UNATTRIBUTED"
  217|     )
  218|     attributed = len(src_mods) - unattr
  219| 
  220|     # Dependency quality
  221|     graph_absent = sum(
  222|         1 for o in objects if o.get("graph_dot_agreement") == "ABSENT_STALE_GRAPH"
  223|     )
  224|     ast_ok = sum(1 for o in objects if not o.get("parse_error"))
  225| 
  226|     dims = {
  227|         "physical_coverage": {
  228|             "metric": "Objects with encyclopedia enrichment / Objects on disk",
  229|             "numerator": enc_present,
  230|             "denominator": total,
  231|             "pct": _pct(enc_present, total),
  232|             "status": _status(_pct(enc_present, total), green=95, yellow=80),
  233|             "note": "Encyclopedia is enrichment only; disk universe is denominator (848 code files today).",
  234|         },
  235|         "semantic_coverage": {
  236|             "metric": "Objects mapped to ≥1 Concept (CN-*)",
  237|             "numerator": with_concept,
  238|             "denominator": total,
  239|             "pct": _pct(with_concept, total),
  240|             "status": _status(_pct(with_concept, total), green=50, yellow=10),
  241|             "note": (
  242|                 "PR-4/PR-5: CN-001..CN-015 + 10 BDs with expanded globs (~93 objects with concept). "
  243|                 "YELLOW at ~11%. Further CN (~50 target) and BD waves raise this; object join is "
  244|                 "member-driven, not concept-count-driven."
  245|             ),
  246|         },
  247|         "boundary_coverage": {
  248|             "metric": "Objects with owning Boundary (BD-*)",
  249|             "numerator": with_boundary,
  250|             "denominator": total,
  251|             "pct": _pct(with_boundary, total),
  252|             "status": _status(_pct(with_boundary, total), green=50, yellow=10),
  253|             "note": (
  254|                 "PR-5: 10 boundaries (BD-001..BD-010) with expanded globs (~94 claimed files). "
  255|                 "Spine floor still 11/11. Further seams (~30–40 target) remain for later waves."
  256|             ),
  257|         },
  258|         "journey_coverage": {
  259|             "metric": "Objects participating in ≥1 Journey step",
  260|             "numerator": with_journey,
  261|             "denominator": total,
  262|             "pct": _pct(with_journey, total),
  263|             "status": _status(_pct(with_journey, total), green=30, yellow=5),
  264|             "note": (
  265|                 "JN-001 full 7-step candle journey (PR-3/PR-5 BD rewiring). Object participation "
  266|                 "follows step member sets; JN-002..005 not yet authored."
  267|             ),
  268|         },
  269|         "contract_coverage": {
  270|             "metric": "Objects with config key / script registry / contract-path hint",
  271|             "numerator": with_contract,
  272|             "denominator": total,
  273|             "pct": _pct(with_contract, total),
  274|             "status": _status(_pct(with_contract, total), green=60, yellow=30),
  275|             "note": "Heuristic contract surface — not formal MC-* seals (still OPEN).",
  276|         },
  277|         "authority_coverage": {
  278|             "metric": "Objects with boundary/regime/relevance authority posture",
  279|             "numerator": with_authority,
  280|             "denominator": total,
  281|             "pct": _pct(with_authority, total),
  282|             "status": _status(_pct(with_authority, total), green=90, yellow=70),
  283|             "note": "owner_surface remains 100% UNATTRIBUTED; authority uses boundary+regime+encyclopedia relevance.",
  284|         },
  285|         "evidence_coverage": {
  286|             "metric": "Objects linked to findings/framework/tests/doc citations",
  287|             "numerator": with_evidence,
  288|             "denominator": total,
  289|             "pct": _pct(with_evidence, total),
  290|             "status": _status(_pct(with_evidence, total), green=60, yellow=30),
  291|             "note": "tests_importing is AST-proven; test_text_references are TEXT_REFERENCE only.",
  292|         },
  293|         "dependency_coverage": {
  294|             "metric": "Objects with ≥1 AST import edge (imports or imported_by)",
  295|             "numerator": with_dep,
  296|             "denominator": total,
  297|             "pct": _pct(with_dep, total),
  298|             "status": _status(_pct(with_dep, total), green=80, yellow=50),
  299|             "note": "AST census covers src+scripts; graph.dot is corroboration only and src-scoped/stale.",
  300|         },
  301|         "attribution_coverage": {
  302|             "metric": "src/ modules with owner_surface ≠ UNATTRIBUTED",
  303|             "numerator": attributed,
  304|             "denominator": len(src_mods),
  305|             "pct": _pct(attributed, len(src_mods)),
  306|             "status": _status(_pct(attributed, len(src_mods)), green=50, yellow=5),
  307|             "note": "Currently ~0% — attribution overlays not authored; use owner_boundary instead.",
  308|         },
  309|         "behavior_coverage": behavior,
  310|         "book_coverage": {
  311|             "metric": "Objects with encyclopedia phase OR book_status enrichment",
  312|             "numerator": max(phase_set, book_status_set, enc_present),
  313|             "denominator": total,
  314|             "pct": _pct(max(phase_set, book_status_set, enc_present), total),
  315|             "status": _status(
  316|                 _pct(max(phase_set, book_status_set, enc_present), total),
  317|                 green=95,
  318|                 yellow=85,
  319|             ),
  320|             "note": "Canonical Book + Encyclopedia documentation layer — strong but ≠ semantic coverage.",
  321|         },
  322|     }
  323| 
  324|     # Composite: honest "not yet" until semantic dims clear floors
  325|     semantic_dims = (
  326|         "semantic_coverage",
  327|         "boundary_coverage",
  328|         "journey_coverage",
  329|         "behavior_coverage",
  330|         "attribution_coverage",
  331|     )
  332|     all_green = all(dims[d]["status"] == "GREEN" for d in dims)
  333|     semantic_ok = all(dims[d]["status"] != "RED" for d in semantic_dims)
  334|     overall = (
  335|         "YES — multi-dimension floors met"
  336|         if all_green
  337|         else (
  338|             "PARTIAL — documentation strong; semantic OS skeleton only"
  339|             if dims["book_coverage"]["pct"] >= 85 and not semantic_ok
  340|             else "NO — incomplete coverage"
  341|         )
  342|     )
  343| 
  344|     return {
  345|         "_doc": (
  346|             "Repository Semantic Coverage Dashboard — GENERATED by "
  347|             "scripts/governance/coverage_dashboard.py. Disk universe is the denominator. "
  348|             "Documentation coverage ≠ semantic coverage."
  349|         ),
  350|         "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  351|         "universe": universe,
  352|         "total_objects": total,
  353|         "base_coverage_report": base,
  354|         "dimensions": dims,
  355|         "overall_answer": {
  356|             "is_entire_codebase_covered": overall,
  357|             "verdict": "NOT_YET" if not all_green else "YES",
  358|             "documentation_layer": "STRONG",
  359|             "semantic_layer": "SKELETON" if not semantic_ok else "MATURE",
  360|             "blocking_gaps": [
  361|                 d
  362|                 for d in dims
  363|                 if dims[d]["status"] == "RED"
  364|             ],
  365|             "next_actions": [
  366|                 "PR-6: module_attribution overlays (DECISION_SPINE + FEATURE) so owner_surface leaves UNATTRIBUTED",
  367|                 "Continue concepts toward ~50 (MeasurementContract, AuthorityLadder, sidecars)",
  368|                 "Author JN-002 research / JN-003 governance / JN-004 config / JN-005 agent journeys",
  369|                 "PR-7: semantic_impact.py + query \"what breaks\"",
  370|                 "PR-8: behavior coverage GREEN_FLOOR hooks",
  371|                 "Optional: further BD wave (~20–40 seams) without shrinking spine floor",
  372|             ],
  373|         },
  374|         "counts_snapshot": {
  375|             "with_concept": with_concept,
  376|             "with_boundary": with_boundary,
  377|             "with_journey": with_journey,
  378|             "with_contract": with_contract,
  379|             "with_authority": with_authority,
  380|             "with_evidence": with_evidence,
  381|             "with_dependency_edge": with_dep,
  382|             "encyclopedia_present": enc_present,
  383|             "src_modules": len(src_mods),
  384|             "owner_surface_unattributed": unattr,
  385|             "graph_dot_absent_stale": graph_absent,
  386|             "parse_ok": ast_ok,
  387|         },
  388|     }

### scripts.governance.coverage_dashboard:_has_contract  (scripts/governance/coverage_dashboard.py:68-74)
   68| def _has_contract(obj: dict) -> bool:
   69|     if obj.get("config_keys") or obj.get("config_keys_heuristic"):
   70|         return True
   71|     if obj.get("script_registry"):
   72|         return True
   73|     path = (obj.get("path") or "").lower()
   74|     return any(h in path for h in _CONTRACT_PATH_HINTS)

### scripts.governance.coverage_dashboard:_has_authority  (scripts/governance/coverage_dashboard.py:77-90)
   77| def _has_authority(obj: dict) -> bool:
   78|     surface = obj.get("owner_surface")
   79|     if surface and surface != "UNATTRIBUTED":
   80|         return True
   81|     if obj.get("owner_boundary"):
   82|         return True
   83|     regime = obj.get("regime")
   84|     if regime in _AUTHORITY_REGIMES:
   85|         return True
   86|     # encyclopedia relevance that implies intentional authority posture
   87|     rel = obj.get("relevance") or ""
   88|     if rel in {"LIVE", "LIVE_OPS", "LIVE_RESEARCH", "RESEARCH", "DORMANT", "ARCHIVED", "INERT_UNTIL_CONFIG"}:
   89|         return True
   90|     return False

### scripts.governance.coverage_dashboard:_has_evidence  (scripts/governance/coverage_dashboard.py:93-104)
   93| def _has_evidence(obj: dict) -> bool:
   94|     if obj.get("findings_evidence"):
   95|         return True
   96|     if obj.get("framework_evidence"):
   97|         return True
   98|     if obj.get("tests_importing"):
   99|         return True
  100|     if obj.get("doc_citations"):
  101|         return True
  102|     if obj.get("test_text_references"):
  103|         return True
  104|     return False

### scripts.governance.coverage_dashboard:_behavior_coverage  (scripts/governance/coverage_dashboard.py:111-182)
  111| def _behavior_coverage() -> dict[str, Any]:
  112|     """Journey steps that resolve concept ∧ boundary (behavior explainability).
  113| 
  114|     Optional object join is reported but not required for the primary ratio —
  115|     skeleton journeys may cite CN/BD before object globs fill in.
  116|     """
  117|     try:
  118|         from governance.semantic_os import SemanticOSRegistry
  119| 
  120|         reg = SemanticOSRegistry.load()
  121|     except Exception as exc:  # noqa: BLE001 — dashboard must not crash if YAML thin
  122|         return {
  123|             "metric": "Journey steps with concept ∧ boundary resolved",
  124|             "numerator": 0,
  125|             "denominator": 0,
  126|             "pct": 0.0,
  127|             "status": "RED",
  128|             "note": f"Could not load SemanticOSRegistry: {exc}",
  129|             "steps_total": 0,
  130|             "steps_resolved": 0,
  131|         }
  132| 
  133|     steps_total = 0
  134|     steps_resolved = 0
  135|     steps_with_objects = 0
  136|     for jn in reg.journeys.values():
  137|         if jn.get("status") not in (None, "ACTIVE", "PROPOSED"):
  138|             continue
  139|         for step in jn.get("steps") or []:
  140|             steps_total += 1
  141|             cn = step.get("concept")
  142|             bd = step.get("boundary")
  143|             cn_ok = bool(cn) and cn in reg.concepts
  144|             bd_ok = bool(bd) and bd in reg.boundaries
  145|             if cn_ok and bd_ok:
  146|                 steps_resolved += 1
  147|                 # object participation: any OBJ listing this journey step id
  148|                 # (filled when objects join journey_steps — measured separately if needed)
  149|                 steps_with_objects += 0  # placeholder; object join counted in object dim
  150| 
  151|     # Inventory completeness floor: a 2-step skeleton can be 100% resolved yet still incomplete.
  152|     # Require a minimum journey depth before GREEN (signal-flow Steps 1–7 ⇒ target ≥7 steps).
  153|     _MIN_STEPS_FOR_GREEN = 7
  154|     ratio = (steps_resolved / steps_total) if steps_total else 0.0
  155|     if steps_total == 0:
  156|         status = "RED"
  157|     elif steps_total < _MIN_STEPS_FOR_GREEN:
  158|         status = "YELLOW" if ratio >= 0.9 else "RED"
  159|     elif ratio >= 0.9:
  160|         status = "GREEN"
  161|     elif ratio >= 0.5:
  162|         status = "YELLOW"
  163|     else:
  164|         status = "RED"
  165| 
  166|     return {
  167|         "metric": "ACTIVE journey steps with concept ∧ boundary resolved",
  168|         "numerator": steps_resolved,
  169|         "denominator": steps_total,
  170|         "pct": round(100.0 * ratio, 1) if steps_total else 0.0,
  171|         "status": status,
  172|         "note": (
  173|             "Behavior coverage = can every declared journey step be explained by a concept "
  174|             "and boundary? Object participation is journey_coverage on OBJs. "
  175|             f"GREEN also requires ≥{_MIN_STEPS_FOR_GREEN} declared steps (full candle journey depth); "
  176|             f"skeleton with {steps_total} steps stays YELLOW even if fully resolved."
  177|         ),
  178|         "steps_total": steps_total,
  179|         "steps_resolved": steps_resolved,
  180|         "min_steps_for_green": _MIN_STEPS_FOR_GREEN,
  181|         "steps_with_object_join_placeholder": steps_with_objects,
  182|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.coverage_dashboard:render_markdown  scripts/governance/coverage_dashboard.py:399  `def render_markdown(dash: dict[str, Any]) -> str:`
- governance.semantic_objects:build_objects  src/governance/semantic_objects.py:485  `def build_objects(`  - Compute the full Object layer. Deterministic: sorted paths, sorted values, no clock reads.
- governance.semantic_objects:coverage_report  src/governance/semantic_objects.py:657  `def coverage_report(objects: list[dict]) -> dict:`  - Publish every denominator gap rather than adopting an artifact's stale row count.
- scripts.governance.coverage_dashboard:_status  scripts/governance/coverage_dashboard.py:391  `def _status(pct: float, green: float, yellow: float) -> str:`
TRIVIAL (omitted, <= 4 lines): _has_dependency_edge, _pct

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

