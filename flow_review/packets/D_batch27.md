EPIC-86 TIER D batch 27 (wave D1): 2 flows, ~1433 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0152#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0152#1/2 (tier D) - root scripts.analysis.phase1_run15a_quantity_role_adjudication:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> adjudicate_ast -> _base -> adjudicate_curated -> _git -> _now
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_run15a_quantity_role_adjudication:adjudicate_curated  (scripts/analysis/phase1_run15a_quantity_role_adjudication.py:91-523)  [WINDOW 91-440 of a 433-line function: names defined above line 91 are out of view - list them under Need to see, do not guess]
   91| def adjudicate_curated(q: dict) -> dict:
   92|     qid = q["id"]
   93| 
   94|     # --- Source fields ---
   95|     if qid in ("Q-RAW-OPEN", "Q-RAW-HIGH", "Q-RAW-LOW", "Q-RAW-CLOSE"):
   96|         return _base(
   97|             q,
   98|             "CANONICAL_SOURCE_FIELD",
   99|             producers=["OHLCV corpus / CandleLoader / FeaturePipeline passthrough"],
  100|             consumers=["FeaturePipeline", "all structure/indicator features", "CRT", "research"],
  101|             crosses_subsystem_boundary=True,
  102|             persisted=True,
  103|             model_input=True,
  104|             training_input=True,
  105|             notes="Raw OHLCV price field; also appears in 38-vector by design",
  106|             adversarial_review={
  107|                 "not_intermediate": True,
  108|                 "not_model_specific": True,
  109|                 "not_label": True,
  110|                 "shared_source": True,
  111|             },
  112|         )
  113| 
  114|     if qid == "Q-VOL-TICK":
  115|         return _base(
  116|             q,
  117|             "CANONICAL_SOURCE_FIELD",
  118|             producers=["MT5 tick volume / FeaturePipeline passthrough when non-all-zero"],
  119|             consumers=["volume_ratio", "volume_spike", "Feature vector consumers"],
  120|             crosses_subsystem_boundary=True,
  121|             persisted=True,
  122|             model_input=True,
  123|             training_input=True,
  124|             known_defects=["T-003 may rewrite under same name (see Q-VOL-PROXY-T003)"],
  125|             notes="Intended source semantic TICK_VOLUME on frozen XAUUSD",
  126|             adversarial_review={"could_be_proxy": "only under T-003 mutation"},
  127|         )
  128| 
  129|     if qid == "Q-VOL-PROXY-T003":
  130|         return _base(
  131|             q,
  132|             "DUPLICATE_IMPLEMENTATION",
  133|             duplicate_of_quantity_id="Q-VOL-RANGE-PROXY-SEPARATE",
  134|             same_name_or_different_name="different_name_vs_proxy_id_but_collides_with_volume",
  135|             formula_relationship="same high-low proxy math as intended separate proxy; wrongly stored under volume",
  136|             temporal_relationship="t",
  137|             source_semantic_relationship="price_range_proxy vs tick_volume",
  138|             known_equivalent_or_divergent="equivalent to range proxy math; divergent from tick volume",
  139|             producers=["FeaturePipeline.compute_volume_features T-003 branch"],
  140|             consumers=["same as volume column consumers when activated"],
  141|             crosses_subsystem_boundary=True,
  142|             notes="Same-name substitution defect — not intentional alias of tick volume",
  143|             evidence_refs=["PASS-A", "feature_pipeline T-003", "FC-0 SEP-B"],
  144|             adversarial_review={"not_intentional_alias_of_tick": True},
  145|         )
  146| 
  147|     if qid == "Q-VOL-RANGE-PROXY-SEPARATE":
  148|         return _base(
  149|             q,
  150|             "CANONICAL_FEATURE_CANDIDATE",
  151|             shared_boundary_evidence=(
  152|                 "Contract-separated identity FEAT-VOLUME_RANGE_PROXY; intended to cross "
  153|                 "pipeline/consumers as explicit proxy distinct from tick volume"
  154|             ),
  155|             producers=["FeatureContract intent / not yet exclusive production path"],
  156|             consumers=["future consumers declaring range-proxy semantic"],
  157|             crosses_subsystem_boundary=True,
  158|             known_collisions=["currently may only exist as T-003 under volume name"],
  159|             current_semantic_identity="high-low price range proxy",
  160|             evidence_refs=["feature_contract_v1 SEP-B", "FC-0"],
  161|             adversarial_review={
  162|                 "could_be_intermediate": False,
  163|                 "could_be_model_specific": False,
  164|                 "shared_intent": True,
  165|             },
  166|         )
  167| 
  168|     # --- Config-dependent temporal variants of swings / vol regime ---
  169|     if qid == "Q-SWING-CAUSAL-ENV":
  170|         return _base(
  171|             q,
  172|             "DUPLICATE_IMPLEMENTATION",
  173|             duplicate_of_quantity_id="Q-SWING-CENTER",
  174|             same_name_or_different_name="same_name",
  175|             formula_relationship="center swing + shift(k) under TRUST_SWING_CAUSAL=1",
  176|             temporal_relationship="causal delayed vs leaking publish-at-t",
  177|             source_semantic_relationship="same high/low",
  178|             known_equivalent_or_divergent="divergent temporal publication",
  179|             producers=["FeaturePipeline env branch"],
  180|             consumers=["same structure consumers when env set"],
  181|             evidence_refs=["feature_pipeline TRUST_SWING_CAUSAL"],
  182|         )
  183| 
  184|     if qid in ("Q-VR-EXPAND", "Q-VR-ROLL"):
  185|         return _base(
  186|             q,
  187|             "DUPLICATE_IMPLEMENTATION",
  188|             duplicate_of_quantity_id="Q-VR-GLOBAL",
  189|             same_name_or_different_name="same_name",
  190|             formula_relationship="expanding or rolling ATR rank vs global rank",
  191|             temporal_relationship="causal vs full-batch",
  192|             source_semantic_relationship="same atr_14",
  193|             known_equivalent_or_divergent="divergent temporal / values",
  194|             producers=["FeaturePipeline TRUST_VOLREGIME_CAUSAL"],
  195|             consumers=["volatility_regime consumers when env set"],
  196|             evidence_refs=["feature_pipeline compute_volatility_regime", "FC-0.5"],
  197|         )
  198| 
  199|     if qid == "Q-BODY-RATIO-NONCANON-LIVE":
  200|         return _base(
  201|             q,
  202|             "DUPLICATE_IMPLEMENTATION",
  203|             duplicate_of_quantity_id="Q-BODY-RATIO",
  204|             same_name_or_different_name="same_name",
  205|             formula_relationship="body/total_wick vs body/range",
  206|             temporal_relationship="t",
  207|             source_semantic_relationship="same OHLC different formula",
  208|             known_equivalent_or_divergent="divergent",
  209|             producers=["live_engine_hook non-canonical path"],
  210|             consumers=["live fusion path conditional"],
  211|             live_only=True,
  212|             model_or_subsystem_specific=True,
  213|             evidence_refs=["F-047 GD-001", "live_engine_hook"],
  214|         )
  215| 
  216|     # --- Intermediates ---
  217|     if qid in ("Q-INTER-LAST-SWING-H", "Q-INTER-LAST-SWING-L", "Q-INTER-RETEST-FLAG"):
  218|         return _base(
  219|             q,
  220|             "IMPLEMENTATION_INTERMEDIATE",
  221|             producers=["FeaturePipeline.compute_structure_liquidity"],
  222|             consumers=["higher_high/lower_low/BOS/liquidity/retest_depth within pipeline"],
  223|             temporary_impl_state=True,
  224|             crosses_subsystem_boundary=False,
  225|             known_temporal_issues=["inherits centered swing leak"],
  226|             adversarial_review={
  227|                 "crosses_boundary": False,
  228|                 "persisted_in_38_vector": False,
  229|                 "consumed_outside_pipeline": "not as public vector member",
  230|                 "model_input_direct": False,
  231|                 "semantic_dependents_inside_pipeline": True,
  232|             },
  233|             notes="Not in CANONICAL_FEATURES 38-vector; feeds structure features",
  234|             evidence_refs=["feature_pipeline", "FC-0.5 graph intermediates"],
  235|         )
  236| 
  237|     # --- Intentional multi-site body_ratio ---
  238|     if qid == "Q-BODY-RATIO":
  239|         return _base(
  240|             q,
  241|             "CANONICAL_FEATURE_CANDIDATE",
  242|             shared_boundary_evidence=(
  243|                 "body_ratio is in 38-vector; consumed by CRT, BitNet feature map, "
  244|                 "FeatureMonitor drift cols, live snapshots; unified via candle_math F-046"
  245|             ),
  246|             producers=["candle_math", "FeaturePipeline", "CRT"],
  247|             consumers=["CRT", "BitNet (if enabled)", "FeatureMonitor", "backtest vector"],
  248|             crosses_subsystem_boundary=True,
  249|             model_input=True,
  250|             training_input=True,
  251|             persisted=True,
  252|             current_semantic_identity="body/range [0,1]",
  253|             known_collisions=["live non-canonical body/total_wick path Q-BODY-RATIO-NONCANON-LIVE"],
  254|             evidence_refs=["F-046", "CANONICAL_FEATURES", "candle_math"],
  255|             adversarial_review={
  256|                 "could_be_intermediate": False,
  257|                 "could_be_model_specific": False,
  258|                 "could_be_duplicate": "live path is separate record",
  259|                 "shared": True,
  260|             },
  261|         )
  262| 
  263|     # --- FM CRT-specific distinct formulas ---
  264|     if qid == "Q-FM028":
  265|         return _base(
  266|             q,
  267|             "CANONICAL_FEATURE_CANDIDATE",
  268|             shared_boundary_evidence=(
  269|                 "CH-002 displacement_atr_ratio FM-028 emitted in CRT cached_features; "
  270|                 "distinct math from pipeline disp_strength FM-020; BitNet may alias names"
  271|             ),
  272|             producers=["derived_math.displacement_atr_ratio", "crt_engine_v2"],
  273|             consumers=["CRT cached_features", "BitNet map if use_bitnet"],
  274|             crosses_subsystem_boundary=True,
  275|             model_input=True,
  276|             current_semantic_identity="candle_range/atr",
  277|             known_collisions=["historical name disp_strength/disp_str"],
  278|             known_defects=["name collision with FM-020"],
  279|             evidence_refs=["FM-028", "CH-002", "F-050"],
  280|             adversarial_review={
  281|                 "could_be_model_specific": "CRT/BitNet primary; still shared boundary quantity",
  282|                 "could_be_duplicate_of_fm020": "NO — different formula",
  283|             },
  284|         )
  285| 
  286|     if qid == "Q-FM027":
  287|         return _base(
  288|             q,
  289|             "CANONICAL_FEATURE_CANDIDATE",
  290|             shared_boundary_evidence=(
  291|                 "CH-002 displacement_retrace FM-027 in CRT cached_features; "
  292|                 "distinct from pipeline retest_depth FM-021"
  293|             ),
  294|             producers=["derived_math.displacement_retrace", "crt_engine_v2"],
  295|             consumers=["CRT cached_features", "BitNet map if use_bitnet"],
  296|             crosses_subsystem_boundary=True,
  297|             model_input=True,
  298|             current_semantic_identity="cross-candle retrace to displacement open",
  299|             known_collisions=["historical name retest_depth"],
  300|             evidence_refs=["FM-027", "CH-002", "F-050"],
  301|             adversarial_review={"could_be_duplicate_of_fm021": "NO — different formula"},
  302|         )
  303| 
  304|     # --- Model-specific bundles ---
  305|     if qid == "Q-GAUSS-3":
  306|         return _base(
  307|             q,
  308|             "EXPLICIT_MODEL_SPECIFIC_QUANTITY",
  309|             producers=["ema_momentum_kernel"],
  310|             consumers=["EngineRunner gaussian slot"],
  311|             model_or_subsystem_specific=True,
  312|             model_input=True,
  313|             notes="Live 3-feature heuristic scoring over shared features; not a new feature identity",
  314|             evidence_refs=["active_models.yaml gaussian live"],
  315|         )
  316| 
  317|     if qid == "Q-GAUSS-38":
  318|         return _base(
  319|             q,
  320|             "EXPLICIT_MODEL_SPECIFIC_QUANTITY",
  321|             producers=["gaussian 38-dim experimental artifact path"],
  322|             consumers=["unwired experimental"],
  323|             model_or_subsystem_specific=True,
  324|             model_input=True,
  325|             training_input=True,
  326|             notes="38-dim NB experimental; train lineage not recovered in this run",
  327|             evidence_refs=["active_models experimental", "FC-0.5 ARTIFACT_BINDING_UNKNOWN"],
  328|         )
  329| 
  330|     if qid == "Q-BITNET-6":
  331|         return _base(
  332|             q,
  333|             "EXPLICIT_MODEL_SPECIFIC_QUANTITY",
  334|             producers=["CRT BitNet map / BitNetZoneGate"],
  335|             consumers=["BitNet hard-reject when use_bitnet"],
  336|             model_or_subsystem_specific=True,
  337|             model_input=True,
  338|             notes="Consumes shared features; alias risk FM-027/028 into pipeline names",
  339|             evidence_refs=["use_bitnet:false", "FC-0.5"],
  340|         )
  341| 
  342|     if qid == "Q-RR-POLARITY":
  343|         return _base(
  344|             q,
  345|             "EXPLICIT_MODEL_SPECIFIC_QUANTITY",
  346|             producers=["candle_commitment"],
  347|             consumers=["EngineRunner rr slot", "DecisionEngine gate (F-048)"],
  348|             model_or_subsystem_specific=True,
  349|             model_input=True,
  350|             notes="Candle polarity misnamed rr_ratio — engine-local quantity",
  351|             evidence_refs=["F-048", "candle_commitment"],
  352|         )
  353| 
  354|     if qid == "Q-RR-FUSION-38":
  355|         return _base(
  356|             q,
  357|             "EXPLICIT_MODEL_SPECIFIC_QUANTITY",
  358|             producers=["rr_fusion historical path"],
  359|             consumers=["disabled rr_fusion"],
  360|             model_or_subsystem_specific=True,
  361|             model_input=True,
  362|             training_input=True,
  363|             notes="enabled:false; Mahalanobis 38-dim historical",
  364|             evidence_refs=["F-038/044/045"],
  365|         )
  366| 
  367|     if qid == "Q-TRADENET":
  368|         return _base(
  369|             q,
  370|             "EXPLICIT_MODEL_SPECIFIC_QUANTITY",
  371|             producers=["tradenet artifact intent"],
  372|             consumers=["unwired fusion neural slot"],
  373|             model_or_subsystem_specific=True,
  374|             notes="F-005 unwired",
  375|             evidence_refs=["F-005"],
  376|         )
  377| 
  378|     if qid == "Q-ZONE-MEMBER":
  379|         return _base(
  380|             q,
  381|             "EXPLICIT_MODEL_SPECIFIC_QUANTITY",
  382|             producers=["feature_cluster_similarity", "zone_registry.json"],
  383|             consumers=["EngineRunner feature_cluster_similarity"],
  384|             model_or_subsystem_specific=True,
  385|             model_input=True,
  386|             notes="Zone membership geometry — not 38-vector feature",
  387|             evidence_refs=["F-041", "feature_cluster_similarity"],
  388|         )
  389| 
  390|     if qid == "Q-SCORING-DISP":
  391|         return _base(
  392|             q,
  393|             "BLOCKED",
  394|             exact_missing_evidence=(
  395|                 "Full call-site graph and formula proof for scoring_engine local "
  396|                 "disp_strength=move/atr vs FM-020 not established in RUN-1.5A scope"
  397|             ),
  398|             paths_inspected=["RUN-1 residual note", "FC-0.5 unknown list"],
  399|             evidence_found=["name disp_strength appears in scoring residual UNKNOWN"],
  400|             why_terminal_classification_is_not_possible=(
  401|                 "Cannot distinguish EXPLICIT_MODEL_SPECIFIC vs DUPLICATE of Q-FM020 without call-site proof"
  402|             ),
  403|             highest_leverage_next_search="AST/grep scoring_engine and engines for move/atr disp_strength",
  404|         )
  405| 
  406|     if qid == "Q-CRT-FEATURE-BUILDER":
  407|         return _base(
  408|             q,
  409|             "BLOCKED",
  410|             exact_missing_evidence="Complete call-site reachability and formula set of crt_feature_builder.py",
  411|             paths_inspected=["RUN-1 note git-modified crt_feature_builder", "F-046 orphan claim history"],
  412|             evidence_found=["module exists; historical claim of zero call sites may be stale"],
  413|             why_terminal_classification_is_not_possible=(
  414|                 "May be PROVEN_UNREACHABLE or IMPLEMENTATION_INTERMEDIATE or DUPLICATE — not proven"
  415|             ),
  416|             highest_leverage_next_search="import graph + grep crt_feature_builder callers",
  417|         )
  418| 
  419|     if qid == "Q-DATASET-BUILDER":
  420|         return _base(
  421|             q,
  422|             "TRAINING_ONLY_QUANTITY",
  423|             producers=["dataset_builder.build_feature_vector"],
  424|             consumers=["LiveEngine.process", "training dataset construction"],
  425|             training_only=False,  # also live trade-event path
  426|             training_input=True,
  427|             model_input=True,
  428|             notes=(
  429|                 "Trade-event vector assembly from trade_data; training-primary but also live_engine. "
  430|                 "PRIMARY_ROLE=TRAINING_ONLY_QUANTITY as dominant historical role; live reuse noted."
  431|             ),
  432|             evidence_refs=["dataset_builder", "live_engine.py"],
  433|         )
  434| 
  435|     if qid in ("Q-RESEARCH-INDICATORS", "Q-SECONDLOW", "Q-REGIME-LABELER", "Q-MARKOV-FORECAST"):
  436|         return _base(
  437|             q,
  438|             "RESEARCH_ONLY_QUANTITY",
  439|             producers=list(q.get("impl") or []),
  440|             consumers=["research qualification / program experiments"],
TRIVIAL (omitted, <= 4 lines): _now

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
dump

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


============================== PACKET D-0152#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0152#2/2 (tier D) - root scripts.analysis.phase1_run15a_quantity_role_adjudication:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> adjudicate_ast -> _base -> adjudicate_curated -> _git -> _now
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_run15a_quantity_role_adjudication:adjudicate_curated  (scripts/analysis/phase1_run15a_quantity_role_adjudication.py:91-523)  [WINDOW 411-523 of a 433-line function: names defined above line 411 are out of view - list them under Need to see, do not guess]
   91| def adjudicate_curated(q: dict) -> dict:
   92|     qid = q["id"]
   93| 
   94|     # --- Source fields ---
   95|     if qid in ("Q-RAW-OPEN", "Q-RAW-HIGH", "Q-RAW-LOW", "Q-RAW-CLOSE"):
   96|         return _base(
   97|             q,
  ...
  411|             paths_inspected=["RUN-1 note git-modified crt_feature_builder", "F-046 orphan claim history"],
  412|             evidence_found=["module exists; historical claim of zero call sites may be stale"],
  413|             why_terminal_classification_is_not_possible=(
  414|                 "May be PROVEN_UNREACHABLE or IMPLEMENTATION_INTERMEDIATE or DUPLICATE — not proven"
  415|             ),
  416|             highest_leverage_next_search="import graph + grep crt_feature_builder callers",
  417|         )
  418| 
  419|     if qid == "Q-DATASET-BUILDER":
  420|         return _base(
  421|             q,
  422|             "TRAINING_ONLY_QUANTITY",
  423|             producers=["dataset_builder.build_feature_vector"],
  424|             consumers=["LiveEngine.process", "training dataset construction"],
  425|             training_only=False,  # also live trade-event path
  426|             training_input=True,
  427|             model_input=True,
  428|             notes=(
  429|                 "Trade-event vector assembly from trade_data; training-primary but also live_engine. "
  430|                 "PRIMARY_ROLE=TRAINING_ONLY_QUANTITY as dominant historical role; live reuse noted."
  431|             ),
  432|             evidence_refs=["dataset_builder", "live_engine.py"],
  433|         )
  434| 
  435|     if qid in ("Q-RESEARCH-INDICATORS", "Q-SECONDLOW", "Q-REGIME-LABELER", "Q-MARKOV-FORECAST"):
  436|         return _base(
  437|             q,
  438|             "RESEARCH_ONLY_QUANTITY",
  439|             producers=list(q.get("impl") or []),
  440|             consumers=["research qualification / program experiments"],
  441|             research_only=True,
  442|             crosses_subsystem_boundary=False,
  443|             evidence_refs=list(q.get("evidence") or []),
  444|         )
  445| 
  446|     # --- Remaining curated → pipeline shared features ---
  447|     shared_pipeline = {
  448|         "Q-EMA-FAST", "Q-EMA-SLOW", "Q-ATR", "Q-VOL-RATIO", "Q-VOL-SPIKE",
  449|         "Q-EMA-SPREAD", "Q-MOMENTUM", "Q-RSI", "Q-MACD-L", "Q-MACD-S", "Q-MACD-H",
  450|         "Q-TREND-BIAS", "Q-TREND-STR", "Q-VOLATILITY-RATIO",
  451|         "Q-SWING-CENTER",
  452|         "Q-STRUCT-HIGHER_HIGH", "Q-STRUCT-LOWER_LOW", "Q-STRUCT-BREAK_OF_STRUCTURE",
  453|         "Q-STRUCT-LIQUIDITY_SWEEP", "Q-STRUCT-SWEEP_DETECTED", "Q-STRUCT-DOUBLE_SWEEP",
  454|         "Q-STRUCT-LIQUIDITY_DISTANCE", "Q-STRUCT-LIQUIDITY_PRESSURE_SCORE",
  455|         "Q-STRUCT-CANDLES_SINCE_RETEST",
  456|         "Q-BODY-SIZE", "Q-WICK-SIZE",
  457|         "Q-FM020", "Q-FM021",
  458|         "Q-VR-GLOBAL",
  459|         "Q-SESSION", "Q-HOUR",
  460|     }
  461|     if qid in shared_pipeline:
  462|         defects = []
  463|         temporal = []
  464|         collisions = []
  465|         if qid == "Q-SWING-CENTER" or qid.startswith("Q-STRUCT-"):
  466|             temporal.append("centered swing inheritance LEAKING (PASS-A / FC-0.5)")
  467|             defects.append("PIT future-bar dependence under default center=True")
  468|         if qid == "Q-FM021":
  469|             temporal.append("retest_depth inherits liquidity_sweep → swing leak")
  470|         if qid == "Q-VR-GLOBAL":
  471|             defects.append("GLOBAL_FIT full-batch ATR rank")
  472|             temporal.append("available_at depends on future rows in batch")
  473|         if qid == "Q-FM020":
  474|             collisions.append("name collision with FM-028")
  475|         if qid == "Q-FM021":
  476|             collisions.append("name collision with FM-027")
  477|         if qid in ("Q-VOL-RATIO", "Q-VOL-SPIKE"):
  478|             defects.append("inherits volume T-003 semantic risk")
  479| 
  480|         boundary = (
  481|             f"{qid} ({q['names']}) is in CANONICAL_FEATURES 38-vector and/or structure "
  482|             f"outputs of FeaturePipeline; consumed by BacktestRunner feature index, "
  483|             f"research paths, and engine-facing feature dicts — shared mathematical surface"
  484|         )
  485|         if qid in ("Q-SWING-CENTER",):
  486|             boundary += "; swing_high/low are vector members and feed multi-feature structure graph"
  487| 
  488|         return _base(
  489|             q,
  490|             "CANONICAL_FEATURE_CANDIDATE",
  491|             shared_boundary_evidence=boundary,
  492|             producers=["FeaturePipeline"],
  493|             consumers=["BacktestRunner", "engines via feature dict", "research using pipeline"],
  494|             crosses_subsystem_boundary=True,
  495|             model_input=True,
  496|             training_input=True,
  497|             persisted=True,
  498|             current_semantic_identity=q.get("formula"),
  499|             known_defects=defects,
  500|             known_collisions=collisions,
  501|             known_temporal_issues=temporal,
  502|             evidence_refs=["feature_schema CANONICAL_FEATURES", "feature_pipeline", "FC-0/0.5"],
  503|             adversarial_review={
  504|                 "could_be_intermediate": qid.startswith("Q-STRUCT-") and False,
  505|                 "could_be_model_specific": False,
  506|                 "could_be_label": False,
  507|                 "could_be_state": False,
  508|                 "could_be_diagnostic": False,
  509|                 "could_be_duplicate": bool(collisions),
  510|                 "could_be_unreachable": False,
  511|                 "conclusion": "shared pipeline vector/structure → CANONICAL_FEATURE_CANDIDATE",
  512|             },
  513|         )
  514| 
  515|     return _base(
  516|         q,
  517|         "BLOCKED",
  518|         exact_missing_evidence=f"No adjudication rule for curated id {qid}",
  519|         paths_inspected=["phase1_run1 universe"],
  520|         evidence_found=[str(q.get("class"))],
  521|         why_terminal_classification_is_not_possible="Unhandled curated id",
  522|         highest_leverage_next_search="manual review",
  523|     )
TRIVIAL (omitted, <= 4 lines): _now

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
dump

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


============================== PACKET D-0157 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0157 (tier D) - root scripts.analysis.phase1_shadow_create_economic_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> assemble_creates -> _load_create_events -> _parse_htf -> _csv_index_by_timestamp -> _age_bucket -> load_bar_features -> attach_features
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_create_economic_census:main  (scripts/analysis/phase1_shadow_create_economic_census.py:464-739)
  464| def main() -> int:
  465|     ap = argparse.ArgumentParser()
  466|     ap.add_argument("--session-run-id", default=SESSION_BIND)
  467|     args = ap.parse_args()
  468|     session_run = args.session_run_id
  469| 
  470|     if not _MS.is_file() or not _CSV.is_file() or not _MANIFEST.is_file():
  471|         print("BLOCKER: missing memory_subsystem / csv / SEM-015 manifest")
  472|         return 2
  473|     try:
  474|         cost_model = ComponentCostModel.from_manifest(
  475|             json.loads(_MANIFEST.read_text(encoding="utf-8")),
  476|             instrument="XAUUSD",
  477|             source=_MANIFEST.name,
  478|         )
  479|     except UnmeasuredCostError as exc:
  480|         print(f"BLOCKER: {exc}")
  481|         return 2
  482| 
  483|     ms = json.loads(_MS.read_text(encoding="utf-8"))
  484|     ce = json.loads(_CE.read_text(encoding="utf-8")) if _CE.is_file() else {}
  485|     funnel = (ce.get("funnel_crosscheck") or ms.get("funnel") or {})
  486|     creates = assemble_creates(ms, ce)
  487|     print(f"assembled creates: {len(creates)} (funnel n={funnel.get('n_memories_created')})")
  488|     oc = Counter(c.get("outcome") for c in creates)
  489|     print("outcomes", dict(oc))
  490|     if len(creates) != 69:
  491|         print(f"BLOCKER: expected 69 creates, got {len(creates)} — refuse to score a partial funnel")
  492|         return 2
  493|     n_unresolved = sum(
  494|         1 for c in creates if c.get("created_idx_source") != "event_timestamp_to_csv"
  495|     )
  496|     if n_unresolved:
  497|         print(f"BLOCKER: {n_unresolved}/69 CREATE timestamps failed CSV join")
  498|         return 2
  499|     offsets = []
  500|     for c in creates:
  501|         try:
  502|             offsets.append(int(c["created_idx"]) - int(c["engine_candle_index"]))
  503|         except (TypeError, ValueError):
  504|             print("BLOCKER: missing created_idx or engine_candle_index after timestamp join")
  505|             return 2
  506|     if not offsets or any(o != offsets[0] for o in offsets):
  507|         print(f"BLOCKER: csv-minus-engine offset not constant: {Counter(offsets)}")
  508|         return 2
  509|     print(
  510|         f"timestamp→CSV join: 69/69 resolved, offset_csv_minus_engine={offsets[0]} "
  511|         f"(engine_candle_index kept; age_at_reset stays engine-domain)"
  512|     )
  513| 
  514|     print("loading dual-construction features...")
  515|     feats = load_bar_features()
  516|     corpus = load_corpus(_CSV)
  517| 
  518|     atrs = []
  519|     for c in creates:
  520|         idx = int(c["created_idx"])
  521|         attach_features(c, feats.get(idx))
  522|         if c.get("pending_dir") not in ("LONG", "SHORT"):
  523|             prev = feats.get(idx - 1) or {}
  524|             d = prev.get("crt_direction")
  525|             if d in ("LONG", "SHORT"):
  526|                 c["pending_dir"] = d
  527|                 c["pending_dir_source"] = "bar_structure.crt_direction_at_created_idx_minus_1"
  528|         # formed_idx / age_at_reset stay engine-domain (overlay). Do not walk
  529|         # parquet DISPLACEMENT occupancy with CSV created_idx — that mixes clocks.
  530|         if c.get("live_atr"):
  531|             atrs.append(c["live_atr"])
  532|     atrs_sorted = sorted(atrs)
  533|     def pct_rank(x):
  534|         if not atrs_sorted or x is None:
  535|             return None
  536|         return round(100.0 * sum(1 for a in atrs_sorted if a <= x) / len(atrs_sorted), 2)
  537|     for c in creates:
  538|         c["atr_percentile_among_creates"] = pct_rank(c.get("live_atr"))
  539|         apct = c["atr_percentile_among_creates"]
  540|         if apct is None:
  541|             c["atr_tercile"] = "UNAVAILABLE"
  542|         elif apct <= 33.333:
  543|             c["atr_tercile"] = "T1_LOW"
  544|         elif apct <= 66.666:
  545|             c["atr_tercile"] = "T2_MID"
  546|         else:
  547|             c["atr_tercile"] = "T3_HIGH"
  548| 
  549|     print("scoring H20..H100 ...")
  550|     for c in creates:
  551|         idx = int(c["created_idx"])
  552|         atr = c.get("live_atr")
  553|         md = c.get("pending_dir")
  554|         td = c.get("trendbias_dir")
  555|         for H in HORIZONS:
  556|             c[f"memory_dir_H{H}"] = _net(corpus, idx, md, atr, H, cost_model)
  557|             c[f"trendbias_dir_H{H}"] = _net(corpus, idx, td, atr, H, cost_model)
  558|             c[f"always_long_H{H}"] = _net(corpus, idx, "LONG", atr, H, cost_model)
  559|             mfe, mae = _mfe_mae(corpus, idx, md, atr, H)
  560|             c[f"memory_mfe_H{H}"] = None if mfe is None else round(mfe, 6)
  561|             c[f"memory_mae_H{H}"] = None if mae is None else round(mae, 6)
  562| 
  563|     # headline H20 arms on the 69
  564|     def col(key):
  565|         return [c[key] for c in creates if c.get(key) is not None]
  566| 
  567|     headline = {
  568|         "memory_dir": _score(col("memory_dir_H20")),
  569|         "trendbias_dir": _score(col("trendbias_dir_H20")),
  570|         "always_long": _score(col("always_long_H20")),
  571|     }
  572| 
  573|     tables = {
  574|         "age_at_reset_bucket": bucket_table(creates, "age_at_reset_bucket", "memory_dir"),
  575|         "pending_dir": bucket_table(creates, "pending_dir", "memory_dir"),
  576|         "parent_crt": bucket_table(creates, "parent_crt", "memory_dir"),
  577|         "session_bucket": bucket_table(creates, "session_bucket", "memory_dir"),
  578|         "t1_t3": bucket_table(creates, "t1_t3", "memory_dir"),
  579|         "outcome": bucket_table(creates, "outcome", "memory_dir"),
  580|         "atr_tercile": bucket_table(creates, "atr_tercile", "memory_dir"),
  581|     }
  582|     ranked = []
  583|     for rows in tables.values():
  584|         ranked.extend(rows)
  585|     ranked = [r for r in ranked if r["n"] >= 5 and r["lift_vs_al"] is not None]
  586|     ranked.sort(key=lambda r: r["lift_vs_al"], reverse=True)
  587| 
  588|     out_dir = _ROOT / "results/analysis/phase1_resolver_replay" / session_run / "create_economic_census"
  589|     out_dir.mkdir(parents=True, exist_ok=True)
  590| 
  591|     artifact = {
  592|         "artifact": "phase1_shadow_create_economic_census",
  593|         "session_run_id": session_run,
  594|         "source_run_id": SOURCE_RUN,
  595|         "generated_at": datetime.now(timezone.utc).isoformat(),
  596|         "claim_class": "DESCRIPTIVE_ONLY",
  597|         "economic_claims_allowed": False,
  598|         "authority": "none",
  599|         "object": (
  600|             "HTF_CHANGED_WHILE_DISPLACEMENT pending-memory CREATE. "
  601|             "Unit=CREATE not RESTORE. n=69."
  602|         ),
  603|         "funnel": {
  604|             "CREATE": 69,
  605|             "EXPIRE_TTL": 45,
  606|             "CLEAR_NON_HTF": 17,
  607|             "RESTORE": 6,
  608|             "OVERWRITE": 1,
  609|             "assembled_outcomes": dict(oc),
  610|         },
  611|         "not_the_question": "find more restores / widen years / widen instruments",
  612|         "headline_H20": headline,
  613|         "bucket_tables_H20_memory_dir": tables,
  614|         "ranked_lift_n_ge_5": ranked,
  615|         "unavailable": {
  616|             "atr_percentile": "no FM percentile on the vector; used rank among the 69 creates",
  617|             "wick_ratio": "no FM wick_ratio; emitted wick_to_range = 1 - body_ratio (diagnostic)",
  618|             "SEM_star": "SEM-* nodes are not per-bar on the dual-construction row",
  619|             "FM_star_full": "full 48-dim vector is on the parquet; this census scores the named bundle",
  620|         },
  621|         "provenance": {
  622|             **_git(),
  623|             "csv_sha256": _sha256_file(_CSV),
  624|             "cost": cost_model.provenance(),
  625|             "memory_subsystem": str(_MS),
  626|             "probe_funnel": funnel,
  627|         },
  628|         "rows": creates,
  629|         "index_join": {
  630|             "four_arm_path": "CSV_PARQUET_BAR_INDEX",
  631|             "create_census_join": "EVENT_TIMESTAMP_TO_CSV",
  632|             "same_defect_as_registry_has": "create_census_context_join was ENGINE_CANDLE_INDEX_PLUS_62 before this rebuild",
  633|             "offset_csv_minus_engine": offsets[0],
  634|             "n_creates_offset_checked": 69,
  635|             "offset_constant": True,
  636|             "funnel_counts": "VALID",
  637|             "rebuild_completed": True,
  638|             "created_idx_source": "event_timestamp_to_csv",
  639|             "age_at_reset": "engine_domain_delta",
  640|             "do_not_infer": [],
  641|         },
  642|     }
  643|     assert_no_claim_keys(artifact)
  644|     json_path = out_dir / "census.json"
  645|     json_path.write_text(json.dumps(artifact, indent=2, default=str), encoding="utf-8")
  646| 
  647|     md = [
  648|         "# Phase-1 shadow CREATE economic census",
  649|         "",
  650|         f"**session_run_id:** `{session_run}`",
  651|         f"**source_run_id:** `{SOURCE_RUN}`",
  652|         "",
  653|         "**Claim class:** DESCRIPTIVE_ONLY · `economic_claims_allowed: false` · no promotion",
  654|         "",
  655|         "**REBUILT 2026-09-10 — timestamp→CSV join.** `created_idx` is event timestamp → CSV/parquet `bar_index`. Funnel 69/45/18/6 unchanged. `engine_candle_index` kept; `age_at_reset` is engine-domain. Load first: `docs/research/phase1_run_20260909_202201_coding_llm_context.yaml`.",
  656|         "",
  657|         "Unit = **CREATE** of HTF-displacement pending memory (n=69), not SHADOW→EXP restore (n=6).",
  658|         "Restore rate given SHADOW_PENDING is already 6/6. Do not optimize that branch.",
  659|         "",
  660|         "## Funnel",
  661|         "",
  662|         "```",
  663|         "69 CREATE",
  664|         "├─ 45 EXPIRE",
  665|         "├─ 17 CLEAR",
  666|         "└─ 6 RESTORE → EXPANSION",
  667|         "```",
  668|         "",
  669|         f"Assembled outcomes: `{dict(oc)}`",
  670|         "",
  671|         "## Headline H20 on all 69 creates",
  672|         "",
  673|         "| Arm | n | E | PF | WR | power |",
  674|         "|---|---:|---:|---:|---:|---|",
  675|     ]
  676|     for name, s in headline.items():
  677|         e = "n/a" if s["expectancy"] is None else f"{s['expectancy']:+.4f}"
  678|         pf = "n/a" if s["PF"] is None else f"{s['PF']:.3f}"
  679|         wr = "n/a" if s["win_rate"] is None else f"{s['win_rate']:.3f}"
  680|         md.append(f"| {name} | {s['n']} | {e} | {pf} | {wr} | {s['power']} |")
  681|     md += ["", "Lift is E(memory_dir | bucket) − E(always_long | same bars).", ""]
  682|     for key, title in (
  683|         ("age_at_reset_bucket", "age_at_reset"),
  684|         ("pending_dir", "pending_dir"),
  685|         ("parent_crt", "parent CRT"),
  686|         ("session_bucket", "session"),
  687|         ("t1_t3", "T1/T3 agree vs disagree"),
  688|         ("outcome", "funnel outcome (diagnostic, not a selector)"),
  689|         ("atr_tercile", "ATR tercile among creates"),
  690|     ):
  691|         md.extend(_md_table(tables[key], title))
  692|     md += [
  693|         "## Ranked lift (n≥5, H20, memory_dir vs always_long on the same creates)",
  694|         "",
  695|         "| Feature | Bucket | n | lift | E | E_AL |",
  696|         "|---|---|---:|---:|---:|---:|",
  697|     ]
  698|     for r in ranked[:20]:
  699|         md.append(
  700|             f"| {r['feature']} | {r['bucket']} | {r['n']} | "
  701|             f"{r['lift_vs_al']:+.4f} | {r['E']:+.4f} | {r['E_always_long']:+.4f} |"
  702|         )
  703|     md += [
  704|         "",
  705|         "No bucket is a promotion. n=69 total; most cells are INSUFFICIENT.",
  706|         "",
  707|         f"JSON: `{json_path.relative_to(_ROOT).as_posix()}`",
  708|         "",
  709|     ]
  710|     md_path = out_dir / "census.md"
  711|     md_text = "\n".join(md)
  712|     md_path.write_text(md_text, encoding="utf-8")
  713|     _NOTE.write_text(md_text, encoding="utf-8")
  714| 
  715|     print("\n=== HEADLINE H20 (n=69 CREATE) ===")
  716|     print(f"{'arm':16s} {'n':>4s} {'E':>10s} {'PF':>8s} {'WR':>8s}")
  717|     for name, s in headline.items():
  718|         e = f"{s['expectancy']:+.4f}" if s["expectancy"] is not None else "n/a"
  719|         pf = f"{s['PF']:.3f}" if s["PF"] is not None else "n/a"
  720|         wr = f"{100*s['win_rate']:.1f}%" if s["win_rate"] is not None else "n/a"
  721|         print(f"{name:16s} {s['n']:4d} {e:>10s} {pf:>8s} {wr:>8s}")
  722|     print("\n=== age_at_reset ===")
  723|     for r in tables["age_at_reset_bucket"]:
  724|         print(f"  {r['bucket']:>4s} n={r['n']:2d} E={r['E']} lift={r['lift_vs_al']}")
  725|     print("=== pending_dir ===")
  726|     for r in tables["pending_dir"]:
  727|         print(f"  {r['bucket']:6s} n={r['n']:2d} E={r['E']} lift={r['lift_vs_al']}")
  728|     print("=== parent_crt ===")
  729|     for r in tables["parent_crt"]:
  730|         print(f"  {r['bucket']:16s} n={r['n']:2d} E={r['E']} lift={r['lift_vs_al']}")
  731|     print("=== session ===")
  732|     for r in tables["session_bucket"]:
  733|         print(f"  {r['bucket']:24s} n={r['n']:2d} E={r['E']} lift={r['lift_vs_al']}")
  734|     print("=== T1/T3 ===")
  735|     for r in tables["t1_t3"]:
  736|         print(f"  {r['bucket']:12s} n={r['n']:2d} E={r['E']} lift={r['lift_vs_al']}")
  737|     print(f"\nJSON {json_path}")
  738|     print("DESCRIPTIVE ONLY — economic_claims_allowed=false")
  739|     return 0

### scripts.analysis.phase1_shadow_create_economic_census:assemble_creates  (scripts/analysis/phase1_shadow_create_economic_census.py:207-276)
  207| def assemble_creates(ms: dict, ce: dict) -> list[dict]:
  208|     """Spine = 69 RESET DISP+HTF events. Overlay by engine candle_index.
  209| 
  210|     created_idx for parquet/H20 is the CSV row of event_timestamp, not engine index.
  211|     age_at_reset stays an engine-domain delta (both ends engine-indexed).
  212|     """
  213|     spine = _load_create_events()
  214|     by_idx: dict[int, dict] = {}
  215|     for i, rec in enumerate(spine, start=1):
  216|         rec["memory_id"] = i
  217|         by_idx[int(rec["engine_candle_index"])] = rec
  218| 
  219|     def overlay(created_idx, **fields) -> None:
  220|         rec = by_idx.get(int(created_idx))
  221|         if rec is None:
  222|             return
  223|         for k, v in fields.items():
  224|             if v is not None:
  225|                 rec[k] = v
  226| 
  227|     for c in ms.get("create_sample") or []:
  228|         overlay(
  229|             c["created_idx"],
  230|             formed_idx=c.get("formed_idx"),
  231|             pending_dir=c.get("direction"),
  232|             source_htf=c.get("source_htf"),
  233|             ttl_initial=c.get("ttl_initial"),
  234|             sample_memory_id=c.get("memory_id"),
  235|         )
  236|     for e in (ce.get("q2_expire_45_distribution") or {}).get("expire_rows") or ms.get(
  237|         "expire_sample"
  238|     ) or []:
  239|         overlay(
  240|             e["created_idx"],
  241|             formed_idx=e.get("formed_idx"),
  242|             pending_dir=e.get("direction"),
  243|             source_htf=e.get("source_htf"),
  244|             outcome="EXPIRED_TTL",
  245|             closed_idx=e.get("expire_idx"),
  246|         )
  247|     for r in ms.get("all_restores") or []:
  248|         overlay(
  249|             r["created_idx"],
  250|             formed_idx=r.get("formed_idx"),
  251|             pending_dir=r.get("direction"),
  252|             source_htf=r.get("source_htf"),
  253|             outcome="RESTORED_TO_EXPANSION",
  254|             closed_idx=r.get("collapse_idx"),
  255|         )
  256|     ts_to_i = _csv_index_by_timestamp(_CSV)
  257|     out = []
  258|     for rec in sorted(by_idx.values(), key=lambda r: r["engine_candle_index"]):
  259|         eng_created = rec.get("engine_candle_index")
  260|         formed = rec.get("formed_idx")
  261|         rec["age_at_reset"] = (
  262|             int(eng_created) - int(formed)
  263|             if eng_created is not None and formed is not None
  264|             else None
  265|         )
  266|         rec["age_at_reset_bucket"] = _age_bucket(rec["age_at_reset"])
  267|         ts = str(rec.get("event_timestamp") or "").replace("T", " ")[:19]
  268|         csv_i = ts_to_i.get(ts)
  269|         rec["created_idx"] = csv_i
  270|         rec["created_idx_source"] = (
  271|             "event_timestamp_to_csv" if csv_i is not None else "UNRESOLVED"
  272|         )
  273|         if rec.get("outcome") == "UNKNOWN":
  274|             rec["outcome"] = "CLEARED_OR_OVERWRITTEN"
  275|         out.append(rec)
  276|     return out

### scripts.analysis.phase1_shadow_create_economic_census:_load_create_events  (scripts/analysis/phase1_shadow_create_economic_census.py:171-195)
  171| def _load_create_events() -> list[dict]:
  172|     if not _EVENTS.is_file():
  173|         raise FileNotFoundError(f"probe events missing: {_EVENTS}")
  174|     rows = []
  175|     with _EVENTS.open(encoding="utf-8") as fh:
  176|         for line in fh:
  177|             o = json.loads(line)
  178|             if o.get("event") != "RESET":
  179|                 continue
  180|             if o.get("state_from") != "DISPLACEMENT":
  181|                 continue
  182|             reason = str(o.get("reason") or "")
  183|             if "HTF" not in reason:
  184|                 continue
  185|             rows.append(
  186|                 {
  187|                     "engine_candle_index": int(o["candle_index"]),
  188|                     "event_timestamp": o.get("timestamp"),
  189|                     "timestamp": o.get("timestamp"),
  190|                     "reason": reason,
  191|                     "source_htf": _parse_htf(reason),
  192|                     "outcome": "UNKNOWN",
  193|                 }
  194|             )
  195|     return rows

### scripts.analysis.phase1_shadow_create_economic_census:_parse_htf  (scripts/analysis/phase1_shadow_create_economic_census.py:162-168)
  162| def _parse_htf(reason: str) -> Optional[str]:
  163|     # "HTF changed: XAUUSD-HTF-000070 → XAUUSD-HTF-000071"
  164|     if "→" in reason:
  165|         return reason.split("→")[-1].strip()
  166|     if "->" in reason:
  167|         return reason.split("->")[-1].strip()
  168|     return None

### scripts.analysis.phase1_shadow_create_economic_census:_csv_index_by_timestamp  (scripts/analysis/phase1_shadow_create_economic_census.py:198-204)
  198| def _csv_index_by_timestamp(path: Path) -> dict[str, int]:
  199|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot
  200| 
  201|     out: dict[str, int] = {}
  202|     for i, r in enumerate(_corpus_load(path, sequence_check=False).records()):
  203|         out[r["timestamp"]] = i
  204|     return out

### scripts.analysis.phase1_shadow_create_economic_census:_age_bucket  (scripts/analysis/phase1_shadow_create_economic_census.py:150-159)
  150| def _age_bucket(age: Any) -> str:
  151|     try:
  152|         a = int(age)
  153|     except (TypeError, ValueError):
  154|         return "UNKNOWN"
  155|     if a <= 0:
  156|         return "UNKNOWN"
  157|     if a >= 4:
  158|         return "4+"
  159|     return str(a)

### scripts.analysis.phase1_shadow_create_economic_census:load_bar_features  (scripts/analysis/phase1_shadow_create_economic_census.py:279-326)
  279| def load_bar_features() -> dict[int, dict]:
  280|     cglob = (
  281|         str((_RUN_DIR / "XAUUSD_crt_construction.parquet").resolve()).replace("\\", "/")
  282|         + "/**/*.parquet"
  283|     )
  284|     bglob = (
  285|         str((_RUN_DIR / "XAUUSD_bar_structure.parquet").resolve()).replace("\\", "/")
  286|         + "/**/*.parquet"
  287|     )
  288|     con = open_views({"crt": cglob, "bar": bglob})
  289|     df = con.execute(
  290|         """
  291|         SELECT
  292|           c.bar_index,
  293|           c.ontology_state,
  294|           c.engine_state_after,
  295|           c."engine.live_context.live_atr" AS live_atr,
  296|           c."resolver.feature_vector.trend_bias" AS trend_bias,
  297|           c."resolver.feature_vector.ema_spread" AS ema_spread,
  298|           c."resolver.feature_vector.momentum_score" AS momentum_score,
  299|           c."resolver.feature_vector.body_ratio" AS body_ratio,
  300|           c."resolver.feature_vector.body_size" AS body_size,
  301|           c."resolver.feature_vector.candle_range" AS candle_range,
  302|           c."resolver.feature_vector.hour_of_day" AS hour_of_day,
  303|           c."resolver.feature_vector.session" AS session,
  304|           c."resolver.feature_vector.atr" AS atr_rel,
  305|           c."resolver.feature_vector.pdh_distance" AS pdh_distance,
  306|           c."resolver.feature_vector.pdl_distance" AS pdl_distance,
  307|           c."resolver.feature_vector.order_block_distance" AS order_block_distance,
  308|           c."resolver.feature_vector.close" AS close,
  309|           b.crt_direction,
  310|           b.parent_crt_state,
  311|           b.parent_bias,
  312|           b.htf_state,
  313|           b.crt_range_h_ref,
  314|           b.crt_range_l_ref,
  315|           b.crt_range_size,
  316|           b.htf_candle_id
  317|         FROM crt c
  318|         LEFT JOIN bar b ON c.bar_index = b.bar_index
  319|         WHERE c.phase = 'LIVE'
  320|         """
  321|     ).fetchdf()
  322|     con.close()
  323|     out: dict[int, dict] = {}
  324|     for rec in df.to_dict("records"):
  325|         out[int(rec["bar_index"])] = rec
  326|     return out

### scripts.analysis.phase1_shadow_create_economic_census:attach_features  (scripts/analysis/phase1_shadow_create_economic_census.py:339-377)
  339| def attach_features(row: dict, feat: Optional[dict]) -> None:
  340|     if not feat:
  341|         row["feature_status"] = "NO_PARQUET_ROW"
  342|         return
  343|     row["feature_status"] = "OK"
  344|     row["t1_state"] = feat.get("ontology_state")  # resolver
  345|     row["t3_state"] = feat.get("engine_state_after")  # engine
  346|     t1, t3 = row["t1_state"], row["t3_state"]
  347|     if t1 is None or t3 is None:
  348|         row["t1_t3"] = "UNAVAILABLE"
  349|     elif t1 == t3:
  350|         row["t1_t3"] = "AGREE"
  351|     else:
  352|         row["t1_t3"] = "DISAGREE"
  353|     row["parent_crt"] = feat.get("parent_crt_state") or "UNAVAILABLE"
  354|     row["parent_bias"] = feat.get("parent_bias")
  355|     row["htf_state"] = feat.get("htf_state")
  356|     row["live_atr"] = _finite(feat.get("live_atr"))
  357|     row["trend_bias"] = _finite(feat.get("trend_bias"))
  358|     row["trendbias_dir"] = _tb_dir(row["trend_bias"])
  359|     row["ema_spread"] = _finite(feat.get("ema_spread"))
  360|     row["momentum_score"] = _finite(feat.get("momentum_score"))
  361|     row["body_ratio"] = _finite(feat.get("body_ratio"))
  362|     br = row["body_ratio"]
  363|     row["wick_to_range"] = None if br is None else round(1.0 - br, 6)
  364|     row["hour_of_day"] = _finite(feat.get("hour_of_day"))
  365|     row["session_code"] = _finite(feat.get("session"))
  366|     row["session_bucket"] = _hour_bucket(row["hour_of_day"])
  367|     row["pdh_distance"] = _finite(feat.get("pdh_distance"))
  368|     row["pdl_distance"] = _finite(feat.get("pdl_distance"))
  369|     row["order_block_distance"] = _finite(feat.get("order_block_distance"))
  370|     close = _finite(feat.get("close"))
  371|     lo = _finite(feat.get("crt_range_l_ref"))
  372|     sz = _finite(feat.get("crt_range_size"))
  373|     if close is not None and lo is not None and sz and sz > 0:
  374|         row["range_position"] = round((close - lo) / sz, 6)
  375|     else:
  376|         row["range_position"] = None
  377|     row["atr_rel"] = _finite(feat.get("atr_rel"))
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- scripts.analysis.phase1_shadow_create_economic_census:_net  scripts/analysis/phase1_shadow_create_economic_census.py:380  `def _net(`
- scripts.analysis.phase1_shadow_create_economic_census:_mfe_mae  scripts/analysis/phase1_shadow_create_economic_census.py:398  `def _mfe_mae(corpus: list[dict], bar_index: int, direction: Optional[str], atr: Optional[float], horizon: int):`
- scripts.analysis.phase1_shadow_create_economic_census:_score  scripts/analysis/phase1_shadow_create_economic_census.py:108  `def _score(xs: list[float]) -> dict:`
- scripts.analysis.phase1_shadow_create_economic_census:bucket_table  scripts/analysis/phase1_shadow_create_economic_census.py:409  `def bucket_table(rows: list[dict], key: str, dir_key: str, h: int = 20) -> list[dict]:`
- scripts.analysis.phase1_shadow_create_economic_census:_git  scripts/analysis/phase1_shadow_create_economic_census.py:85  `def _git() -> dict:`
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- research.probes.governance:assert_no_claim_keys  src/research/probes/governance.py:9  `def assert_no_claim_keys(obj: Any, path: str = "") -> None:`  - A number that does not exist cannot be quoted. Enforce that mechanically.
- scripts.analysis.phase1_shadow_create_economic_census:_md_table  scripts/analysis/phase1_shadow_create_economic_census.py:448  `def _md_table(rows: list[dict], title: str) -> list[str]:`
- research.costs:ComponentCostModel.from_manifest  src/research/costs.py:152  `def from_manifest(cls, manifest: dict, *, instrument: str, source: str) -> "ComponentCostModel":`  - Build from an `mt5_cost_calibration` manifest dict.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- utils.duckdb_query:open_views  src/utils/duckdb_query.py:370  `def open_views(`  - Open an in-memory DuckDB connection with one VIEW per name→glob entry.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.provenance[2], ?.records[7], col, overlay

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

