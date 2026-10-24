EPIC-86 TIER D batch 25 (wave D1): 3 flows, ~1170 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0146 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0146 (tier D) - root scripts.analysis.phase1_duplicate_formula_identity_closure:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _write -> _canonical_json -> _authority_decisions -> _consumer_bindings -> _follow_up -> _closure_report -> _oracle_checks
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_duplicate_formula_identity_closure:main  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:354-407)
  354| def main() -> int:
  355|     clear_cache()
  356|     binding = require_phase1_frozen_candidate(repo_root=ROOT)
  357|     load_identity_registry(str(REG_PATH))
  358| 
  359|     hashes: dict[str, str] = {}
  360| 
  361|     # registry already on disk — hash it
  362|     reg_text = REG_PATH.read_text(encoding="utf-8")
  363|     # normalize registry to canonical form for determinism
  364|     reg_obj = json.loads(reg_text)
  365|     hashes[REG_PATH.name] = _write(REG_PATH, reg_obj)
  366| 
  367|     auth = _authority_decisions()
  368|     p = GOV / f"phase1_duplicate_implementation_authority_decisions-{DATE}.json"
  369|     hashes[p.name] = _write(p, auth)
  370| 
  371|     cons = _consumer_bindings()
  372|     p = GOV / f"phase1_consumer_identity_bindings-{DATE}.json"
  373|     hashes[p.name] = _write(p, cons)
  374| 
  375|     fu = _follow_up()
  376|     p = GOV / f"phase1_duplicate_formula_follow_up_backlog-{DATE}.json"
  377|     hashes[p.name] = _write(p, fu)
  378| 
  379|     report = _closure_report(binding)
  380|     p = GOV / f"phase1_duplicate_formula_identity_closure-{DATE}.json"
  381|     hashes[p.name] = _write(p, report)
  382| 
  383|     md_path = GOV / f"phase1_duplicate_formula_identity_closure-{DATE}.md"
  384|     md_text = _closure_md(report)
  385|     md_path.write_text(md_text, encoding="utf-8")
  386|     hashes[md_path.name] = hashlib.sha256(md_text.encode("utf-8")).hexdigest()
  387| 
  388|     man = _manifest(hashes)
  389|     p = GOV / f"phase1_duplicate_formula_identity_manifest-{DATE}.json"
  390|     hashes[p.name] = _write(p, man)
  391|     # rewrite manifest with self-hash included
  392|     man["artifact_sha256"] = hashes
  393|     hashes[p.name] = _write(p, man)
  394| 
  395|     # structural floors
  396|     assert get_by_feature_id("FEAT-VOLUME", str(REG_PATH)).formula_id == (
  397|         "FORMULA-SOURCE-TICK-VOLUME"
  398|     )
  399|     assert get_by_feature_id("FEAT-VOLUME_RANGE_PROXY", str(REG_PATH)).formula_id == (
  400|         "FORMULA-PRICE-RANGE-PROXY-HL"
  401|     )
  402| 
  403|     print("DUPLICATE_FORMULA_IDENTITY_PHASE_STATUS=COMPLETE")
  404|     print(f"artifacts={len(hashes)}")
  405|     for k, v in sorted(hashes.items()):
  406|         print(f"  {k}: {v[:16]}…")
  407|     return 0

### scripts.analysis.phase1_duplicate_formula_identity_closure:_authority_decisions  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:43-118)
   43| def _authority_decisions() -> dict:
   44|     return {
   45|         "artifact": "phase1_duplicate_implementation_authority_decisions",
   46|         "date": DATE,
   47|         "decisions": [
   48|             {
   49|                 "family": "VOLUME",
   50|                 "duplicate_pair": ["Q-VOL-PROXY-T003", "Q-VOL-RANGE-PROXY-SEPARATE"],
   51|                 "relationship": "SAME_SEMANTICS_SAME_FORMULA",
   52|                 "selected_authority": "FEAT-VOLUME_RANGE_PROXY / FeaturePipeline.volume_range_proxy",
   53|                 "rejected_path": "T-003 overwrite of df['volume'] with high-low",
   54|                 "rejection_reason": "same-name substitution under source-volume identity",
   55|                 "status": "CANONICAL_IMPLEMENTATION_SELECTED",
   56|             },
   57|             {
   58|                 "family": "VOLUME",
   59|                 "identity": "FEAT-VOLUME",
   60|                 "selected_authority": "source OHLCV passthrough",
   61|                 "status": "CANONICAL_IMPLEMENTATION_SELECTED",
   62|             },
   63|             {
   64|                 "family": "SWING",
   65|                 "relationship": "DIFFERENT_SEMANTICS (temporal publication)",
   66|                 "identities": [
   67|                     "FEAT-SWING_HIGH_CENTERED_BATCH",
   68|                     "FEAT-SWING_LOW_CENTERED_BATCH",
   69|                     "FEAT-SWING_HIGH_CAUSAL_CONFIRMED",
   70|                     "FEAT-SWING_LOW_CAUSAL_CONFIRMED",
   71|                 ],
   72|                 "selected_authority_production_vector": "CENTERED_BATCH columns",
   73|                 "rejected_mutation": "TRUST_SWING_CAUSAL in-place rewrite of swing_high/low",
   74|                 "status": "DISTINCT_SEMANTIC_PRESERVED",
   75|             },
   76|             {
   77|                 "family": "VOLATILITY_REGIME",
   78|                 "relationship": "DIFFERENT_SEMANTICS (rank population + temporal)",
   79|                 "identities": [
   80|                     "FEAT-VOLATILITY_REGIME_GLOBAL_BATCH_RANK",
   81|                     "FEAT-VOLATILITY_REGIME_EXPANDING_CAUSAL_RANK",
   82|                     "FEAT-VOLATILITY_REGIME_ROLLING_CAUSAL_RANK",
   83|                 ],
   84|                 "selected_authority_production_vector": "GLOBAL_BATCH",
   85|                 "rejected_mutation": "TRUST_VOLREGIME_CAUSAL in-place rewrite of volatility_regime",
   86|                 "N_rolling_note": "N=200 provisional implementation param only; not final regime model selection",
   87|                 "status": "DISTINCT_SEMANTIC_PRESERVED",
   88|             },
   89|             {
   90|                 "family": "BODY_RATIO",
   91|                 "relationship": "DIFFERENT_SEMANTICS",
   92|                 "identities": [
   93|                     "FEAT-BODY_TO_RANGE_RATIO",
   94|                     "FEAT-BODY_TO_TOTAL_WICK_RATIO",
   95|                 ],
   96|                 "range_authority": "candle_math.body_ratio / FM-010",
   97|                 "total_wick_authority": "candle_math.body_to_total_wick_ratio / FM-013 + live_engine_hook binding",
   98|                 "status": "DISTINCT_SEMANTIC_PRESERVED",
   99|             },
  100|             {
  101|                 "family": "DISPLACEMENT_RETEST",
  102|                 "relationship": "all pairs DIFFERENT_SEMANTICS",
  103|                 "identities": [
  104|                     "FEAT-DISP_STRENGTH",
  105|                     "FEAT-RETEST_DEPTH",
  106|                     "FEAT-DISPLACEMENT_RETRACE",
  107|                     "FEAT-DISPLACEMENT_ATR_RATIO",
  108|                 ],
  109|                 "authorities": {
  110|                     "FM-020": "derived_math.disp_strength",
  111|                     "FM-021": "derived_math.retest_depth",
  112|                     "FM-027": "derived_math.displacement_retrace",
  113|                     "FM-028": "derived_math.displacement_atr_ratio",
  114|                 },
  115|                 "status": "IDENTITY_CLOSED",
  116|             },
  117|         ],
  118|     }

### scripts.analysis.phase1_duplicate_formula_identity_closure:_consumer_bindings  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:121-143)
  121| def _consumer_bindings() -> dict:
  122|     rows = []
  123|     for ident in all_identities(str(REG_PATH)):
  124|         for c in ident.consumer_bindings:
  125|             rows.append(
  126|                 {
  127|                     "consumer": c,
  128|                     "feature_id": ident.feature_id,
  129|                     "formula_id": ident.formula_id,
  130|                     "formula_version": ident.formula_version,
  131|                     "resolution_mode": "explicit_id"
  132|                     if "legacy" not in c.lower()
  133|                     else "legacy_alias_to_id",
  134|                     "status": ident.status,
  135|                     "family": ident.family,
  136|                 }
  137|             )
  138|     return {
  139|         "artifact": "phase1_consumer_identity_bindings",
  140|         "date": DATE,
  141|         "bindings": rows,
  142|         "blocked": [],
  143|     }

### scripts.analysis.phase1_duplicate_formula_identity_closure:_follow_up  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:146-190)
  146| def _follow_up() -> dict:
  147|     return {
  148|         "artifact": "phase1_duplicate_formula_follow_up_backlog",
  149|         "date": DATE,
  150|         "DIRECTLY_CONNECTED_NEW_RECORDS": [
  151|             "live_engine_hook wick_size = total_wick vs pipeline wick_size = candle_range",
  152|             "volume_range_proxy_ratio explicit column",
  153|             "structure features inherit centered swing temporal semantics",
  154|         ],
  155|         "IN_SCOPE_ADDITIONS": [
  156|             "volume_ratio/spike bind to source volume only",
  157|             "live dual-emit body_to_range_ratio + body_to_total_wick_ratio",
  158|             "research_view columns for env (non-mutating)",
  159|         ],
  160|         "FOLLOW_UP_BACKLOG": [
  161|             {
  162|                 "id": "FU-WICK-SIZE-NAME",
  163|                 "item": "wick_size pipeline range vs live total_wick name collision",
  164|             },
  165|             {
  166|                 "id": "FU-SCORING-DISP",
  167|                 "item": "scoring_engine local disp_strength=move/atr third quantity",
  168|             },
  169|             {
  170|                 "id": "FU-STRUCTURE-CAUSAL-GRAPH",
  171|                 "item": "re-id higher_high/BOS/sweep under causal swing publication",
  172|             },
  173|             {
  174|                 "id": "FU-FC1-A-PIT",
  175|                 "item": "centered-swing leakage remediation (FC1-A)",
  176|             },
  177|             {
  178|                 "id": "FU-FC1-D-VR-SELECT",
  179|                 "item": "select final volatility regime causal formula + freeze N",
  180|             },
  181|             {
  182|                 "id": "FU-BITNET-RETRAIN",
  183|                 "item": "BitNet retrain on non-aliased FM keys",
  184|             },
  185|             {
  186|                 "id": "FU-PROXY-VECTOR",
  187|                 "item": "whether volume_range_proxy joins default 38-vector",
  188|             },
  189|         ],
  190|     }

### scripts.analysis.phase1_duplicate_formula_identity_closure:_closure_report  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:193-239)
  193| def _closure_report(binding) -> dict:
  194|     idents = all_identities(str(REG_PATH))
  195|     families = sorted({i.family for i in idents})
  196|     return {
  197|         "artifact": "phase1_duplicate_formula_identity_closure",
  198|         "date": DATE,
  199|         "require_phase1_frozen_candidate": "PASS",
  200|         "corpus": {
  201|             "physical_path": str(binding.physical_path).replace("\\", "/"),
  202|             "sha256": binding.content_hash_sha256,
  203|             "rows": binding.rows,
  204|             "promoted": False,
  205|         },
  206|         "families_closed": families,
  207|         "identity_count": len(idents),
  208|         "pairwise_fm": {
  209|             "FM-020_vs_FM-021": "DIFFERENT_SEMANTICS",
  210|             "FM-020_vs_FM-027": "DIFFERENT_SEMANTICS",
  211|             "FM-020_vs_FM-028": "DIFFERENT_SEMANTICS",
  212|             "FM-021_vs_FM-027": "DIFFERENT_SEMANTICS",
  213|             "FM-021_vs_FM-028": "DIFFERENT_SEMANTICS",
  214|             "FM-027_vs_FM-028": "DIFFERENT_SEMANTICS",
  215|         },
  216|         "exact_duplicates_removed_from_governed_authority": [
  217|             "T-003 volume column overwrite",
  218|             "TRUST_SWING_CAUSAL in-place mutation of centered swing columns",
  219|             "TRUST_VOLREGIME_CAUSAL in-place mutation of volatility_regime column",
  220|         ],
  221|         "ambiguous_names_eliminated_from_governed_lookup": [
  222|             "volume (proxy no longer shares identity)",
  223|             "swing_high / swing_low (bare name → legacy alias CENTERED only; causal has distinct names)",
  224|             "volatility_regime (bare → legacy alias GLOBAL only; expanding/rolling distinct names)",
  225|             "body_ratio (canonical is body_to_range_ratio; total_wick has distinct name)",
  226|             "disp_strength / retest_depth historical CRT alias collisions (CH-002 emission + registry)",
  227|         ],
  228|         "oracle_checks": _oracle_checks(),
  229|         "flags": {
  230|             "PIT_REMEDIATION_STARTED": False,
  231|             "MODEL_LINEAGE_STARTED": False,
  232|             "MODEL_COMPATIBILITY_EVALUATED": False,
  233|             "RETRAINING_PERFORMED": False,
  234|             "ECONOMIC_CLAIMS_ALLOWED": False,
  235|             "MODEL_ENABLEMENT_CHANGED": False,
  236|             "MODEL_ARTIFACTS_CHANGED": False,
  237|         },
  238|         "DUPLICATE_FORMULA_IDENTITY_PHASE_STATUS": "COMPLETE",
  239|     }

### scripts.analysis.phase1_duplicate_formula_identity_closure:_oracle_checks  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:242-265)
  242| def _oracle_checks() -> dict:
  243|     # body formulas
  244|     br = cm.body_ratio(100.0, 110.0, 95.0, 108.0)
  245|     btw = cm.body_to_total_wick_ratio(100.0, 110.0, 95.0, 108.0)
  246|     assert abs(br - 8.0 / 15.0) < 1e-12
  247|     assert abs(btw - 8.0 / 7.0) < 1e-12
  248|     assert br != btw
  249|     # proxy
  250|     proxy = 110.0 - 95.0
  251|     assert proxy == 15.0
  252|     # FM oracles
  253|     ds = dm.disp_strength(8.0, 0.01, 100.0)  # body/(atr*close)
  254|     rd = dm.retest_depth(100.0, 99.0, 0.01)
  255|     dret = dm.displacement_retrace(105.0, 100.0, 110.0)
  256|     datr = dm.displacement_atr_ratio(15.0, 5.0)
  257|     return {
  258|         "body_to_range": br,
  259|         "body_to_total_wick": btw,
  260|         "price_range_proxy": proxy,
  261|         "fm020_disp_strength": ds,
  262|         "fm021_retest_depth": rd,
  263|         "fm027_displacement_retrace": dret,
  264|         "fm028_displacement_atr_ratio": datr,
  265|     }
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_identity:clear_cache  src/features/feature_identity.py:241  `def clear_cache() -> None:`
- data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:179  `def require_phase1_frozen_candidate(`  - Load + verify; return binding. Fail closed on any drift.
- features.feature_identity:load_identity_registry  src/features/feature_identity.py:82  `def load_identity_registry(path: str | None = None) -> dict:`
- scripts.analysis.phase1_duplicate_formula_identity_closure:_closure_md  scripts/analysis/phase1_duplicate_formula_identity_closure.py:292  `def _closure_md(report: dict) -> str:`
- scripts.analysis.phase1_duplicate_formula_identity_closure:_manifest  scripts/analysis/phase1_duplicate_formula_identity_closure.py:268  `def _manifest(hashes: dict) -> dict:`
- features.feature_identity:get_by_feature_id  src/features/feature_identity.py:143  `def get_by_feature_id(feature_id: str, path: str | None = None) -> FeatureIdentity:`
- features.feature_identity:all_identities  src/features/feature_identity.py:138  `def all_identities(path: str | None = None) -> list[FeatureIdentity]:`
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- features.candle_math:body_to_total_wick_ratio  src/features/candle_math.py:64  `def body_to_total_wick_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Distinct semantic: body_size / total_wick (unbounded above 1 when body > wicks).
- features.derived_math:disp_strength  src/features/derived_math.py:31  `def disp_strength(`  - Displacement strength: clip(body_size / (atr * close), clip_low, clip_high), NaN when
- features.derived_math:retest_depth  src/features/derived_math.py:56  `def retest_depth(`  - Retest depth: clip(|close - ema_fast| / (atr * close), clip_low, clip_high), 0.0 when
- features.derived_math:displacement_retrace  src/features/derived_math.py:162  `def displacement_retrace(retest_close: float, disp_open: float, disp_close: float) -> float:`  - FM-027 (F-050 remediation CH-001): CROSS-CANDLE retracement — how far the retest close moved
TRIVIAL (omitted, <= 4 lines): _write, _canonical_json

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


============================== PACKET D-0148 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0148 (tier D) - root scripts.analysis.phase1_resolver_replay_evidence:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _parse_ts -> _normalize_ts -> _resolver_create_funnel [i] -> _legacy_engine_shadow_main [i] -> run_shadow_collapse_replay -> _install_collapse_capture -> _load_trend_bias_by_ts -> _dir_to_long_short
- Called from: scripts.analysis.phase1_resolver_replay_evidence:_resolver_create_census_main, scripts.analysis.phase1_resolver_replay_evidence:main, scripts.analysis.phase1_resolver_replay_evidence:run_resolver_memory_replay

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_resolver_replay_evidence:_parse_ts  (scripts/analysis/phase1_resolver_replay_evidence.py:415-431)
  415| def _parse_ts(ts: Any):
  416|     if ts is None:
  417|         return None
  418|     if hasattr(ts, "to_pydatetime"):
  419|         try:
  420|             return ts.to_pydatetime()
  421|         except Exception:
  422|             pass
  423|     if isinstance(ts, datetime):
  424|         return ts
  425|     s = _normalize_ts(ts)
  426|     for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
  427|         try:
  428|             return datetime.strptime(s, fmt)
  429|         except ValueError:
  430|             continue
  431|     return ts

### scripts.analysis.phase1_resolver_replay_evidence:_normalize_ts  (scripts/analysis/phase1_resolver_replay_evidence.py:404-412)
  404| def _normalize_ts(ts: str) -> str:
  405|     s = str(ts).replace("T", " ").strip()
  406|     if "." in s:
  407|         s = s.split(".")[0]
  408|     if "+" in s:
  409|         s = s.split("+")[0].strip()
  410|     if s.endswith("Z"):
  411|         s = s[:-1].strip()
  412|     return s

### scripts.analysis.phase1_resolver_replay_evidence:_resolver_create_funnel  (scripts/analysis/phase1_resolver_replay_evidence.py:914-934)
  914| def _resolver_create_funnel(creates: list[dict]) -> dict:
  915|     counts = Counter(c.get("outcome") for c in creates)
  916|     n = len(creates)
  917|     n_shadow = sum(1 for c in creates if c.get("reached_shadow_pending"))
  918|     n_exp = int(counts.get("SHADOW_PENDING_TO_EXPANSION") or 0)
  919|     n_sh_range = int(counts.get("SHADOW_PENDING_TO_RANGE") or 0)
  920|     return {
  921|         "CREATE": n,
  922|         "EXPIRED_TTL": int(counts.get("EXPIRED_TTL") or 0),
  923|         "CLEARED_NON_HTF_RESET": int(counts.get("CLEARED_NON_HTF_RESET") or 0),
  924|         "OVERWRITTEN_BY_NEW_MEMORY": int(counts.get("OVERWRITTEN_BY_NEW_MEMORY") or 0),
  925|         "SHADOW_PENDING": n_shadow,
  926|         "SHADOW_PENDING_TO_EXPANSION": n_exp,
  927|         "SHADOW_PENDING_TO_RANGE": n_sh_range,
  928|         "UNRESOLVED_AT_EOF": int(counts.get("UNRESOLVED_AT_EOF") or 0),
  929|         "outcome_counts": dict(counts),
  930|         "P_SHADOW_PENDING_given_CREATE": (n_shadow / n) if n else None,
  931|         "P_EXPANSION_given_SHADOW_PENDING": (n_exp / n_shadow) if n_shadow else None,
  932|         "P_EXPANSION_given_CREATE": (n_exp / n) if n else None,
  933|         "P_RANGE_given_SHADOW_PENDING": (n_sh_range / n_shadow) if n_shadow else None,
  934|     }

### scripts.analysis.phase1_resolver_replay_evidence:_legacy_engine_shadow_main  (scripts/analysis/phase1_resolver_replay_evidence.py:1311-1398)
 1311| def _legacy_engine_shadow_main(args, out_dir: Path, csv_path: Path, cost_model) -> int:
 1312|     """Historical n=6 engine-shadow object. Not the authorized four-arm."""
 1313|     collapses_path = out_dir / "collapses.json"
 1314|     if args.skip_replay and collapses_path.is_file():
 1315|         collapses = json.loads(collapses_path.read_text(encoding="utf-8"))
 1316|         print(f"reused collapses: {len(collapses)} from {collapses_path}")
 1317|     else:
 1318|         print("running ENGINE SHADOW→EXP collapse replay (legacy object)...")
 1319|         collapses = run_shadow_collapse_replay(csv_path, args.instrument, out_dir)
 1320|         collapses_path.write_text(json.dumps(collapses, indent=2), encoding="utf-8")
 1321|         print(f"captured collapses: {len(collapses)} → {collapses_path}")
 1322| 
 1323|     trend_by_ts, atr_by_ts = _load_trend_bias_by_ts(Path(args.bar_matrix))
 1324|     corpus = load_corpus(csv_path)
 1325| 
 1326|     for ep in collapses:
 1327|         key = _normalize_ts(ep["timestamp"])
 1328|         ep["trend_bias"] = trend_by_ts.get(key)
 1329|         ep["trend_bias_ts_key"] = key
 1330|         if ep.get("atr_abs") is None:
 1331|             ep["atr_abs"] = atr_by_ts.get(key)
 1332|         ep["memory_direction"] = _dir_to_long_short(ep.get("pending_displacement_dir"))
 1333|         ep["trendbias_direction"] = _tb_to_long_short(ep.get("trend_bias"))
 1334| 
 1335|     n_universe = len(collapses)
 1336|     mem_nets, mem_eligible = [], 0
 1337|     for ep in collapses:
 1338|         d = ep["memory_direction"]
 1339|         if d is None:
 1340|             ep["memory_skip"] = "no_pending_displacement_dir"
 1341|             continue
 1342|         mem_eligible += 1
 1343|         atr = ep.get("atr_abs")
 1344|         if not atr or atr <= 0:
 1345|             ep["memory_skip"] = "no_atr"
 1346|             continue
 1347|         net = _net_r(corpus, ep["candle_index"], d, float(atr), cost_model)
 1348|         if net is None:
 1349|             ep["memory_skip"] = "horizon_truncated"
 1350|             continue
 1351|         ep["memory_net_R"] = net
 1352|         ep["memory_skip"] = None
 1353|         mem_nets.append(net)
 1354| 
 1355|     tb_nets, tb_eligible = [], 0
 1356|     for ep in collapses:
 1357|         d = ep["trendbias_direction"]
 1358|         if d is None:
 1359|             ep["trendbias_skip"] = "trend_bias_zero_or_missing"
 1360|             continue
 1361|         tb_eligible += 1
 1362|         atr = ep.get("atr_abs")
 1363|         if not atr or atr <= 0:
 1364|             ep["trendbias_skip"] = "no_atr"
 1365|             continue
 1366|         net = _net_r(corpus, ep["candle_index"], d, float(atr), cost_model)
 1367|         if net is None:
 1368|             ep["trendbias_skip"] = "horizon_truncated"
 1369|             continue
 1370|         ep["trendbias_net_R"] = net
 1371|         ep["trendbias_skip"] = None
 1372|         tb_nets.append(net)
 1373| 
 1374|     atr_by_index: dict[int, float] = {}
 1375|     for i, row in enumerate(corpus):
 1376|         key = row["ts"].strftime("%Y-%m-%d %H:%M:%S")
 1377|         if key in atr_by_ts:
 1378|             atr_by_index[i] = atr_by_ts[key]
 1379|     al_nets, al_universe = [], 0
 1380|     for i in range(len(corpus)):
 1381|         if (i % STRIDE) != 0:
 1382|             continue
 1383|         al_universe += 1
 1384|         atr = atr_by_index.get(i)
 1385|         if not atr or atr <= 0:
 1386|             continue
 1387|         net = _net_r(corpus, i, "LONG", float(atr), cost_model)
 1388|         if net is None:
 1389|             continue
 1390|         al_nets.append(net)
 1391| 
 1392|     mem_row = _scoreboard_row("Resolver-Memory", mem_nets, n_universe=n_universe, n_eligible=mem_eligible)
 1393|     tb_row = _scoreboard_row("Resolver-TrendBias", tb_nets, n_universe=n_universe, n_eligible=tb_eligible)
 1394|     al_row = _scoreboard_row("Always-Long", al_nets, n_universe=al_universe, n_eligible=al_universe)
 1395|     case_call = _call_case(mem_row, tb_row, al_row)
 1396|     print("LEGACY engine-shadow object — not the authorized four-arm.")
 1397|     _print_scoreboard([mem_row, tb_row, al_row], "legacy-engine-shadow", case_call)
 1398|     return 0

### scripts.analysis.phase1_resolver_replay_evidence:run_shadow_collapse_replay  (scripts/analysis/phase1_resolver_replay_evidence.py:526-544)
  526| def run_shadow_collapse_replay(csv_path: Path, instrument: str, output_dir: Path) -> list[dict]:
  527|     """ENGINE StateMachine SHADOW→EXP capture. Different object from resolver SHADOW→EXP."""
  528|     _Capture.collapses = []
  529|     restore = _install_collapse_capture()
  530|     try:
  531|         crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
  532|         cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  533|         cfg.instrument = instrument
  534|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
  535|         loader = CandleLoader(str(csv_path), instrument)
  536|         runner = BacktestRunner(
  537|             cfg,
  538|             csv_path=str(csv_path),
  539|             overrides={"diagnostic": "phase1_resolver_replay_evidence"},
  540|         )
  541|         runner.run(loader.stream(), loader.count(), str(output_dir / "bt_run"))
  542|     finally:
  543|         restore()
  544|     return list(_Capture.collapses)

### scripts.analysis.phase1_resolver_replay_evidence:_install_collapse_capture  (scripts/analysis/phase1_resolver_replay_evidence.py:204-238)
  204| def _install_collapse_capture():
  205|     """Capture pending_displacement_dir at ENGINE SHADOW→EXP collapse.
  206| 
  207|     Kept for sample_acquisition.py. This is NOT the frozen four-arm resolver object.
  208|     """
  209|     orig = StateMachine.try_shadow_pending_to_expansion
  210| 
  211|     def patched(self, state, candle, ev_logger=None):
  212|         pending_dir = state.pending_displacement_dir
  213|         pending_formed = state.pending_displacement_formed_idx
  214|         pending_src = state.pending_displacement_source_htf
  215|         atr_abs = getattr(state, "atr_abs", None)
  216|         ok = orig(self, state, candle, ev_logger)
  217|         if ok:
  218|             _Capture.collapses.append(
  219|                 {
  220|                     "candle_index": int(candle.index),
  221|                     "timestamp": str(getattr(candle, "timestamp", "")),
  222|                     "pending_displacement_dir": (
  223|                         pending_dir.name if pending_dir is not None else "NONE"
  224|                     ),
  225|                     "pending_displacement_formed_idx": pending_formed,
  226|                     "pending_displacement_source_htf": pending_src or None,
  227|                     "atr_abs": float(atr_abs) if atr_abs else None,
  228|                     "action": "SHADOW_EXPANSION_CONFIRMED",
  229|                 }
  230|             )
  231|         return ok
  232| 
  233|     StateMachine.try_shadow_pending_to_expansion = patched
  234| 
  235|     def restore():
  236|         StateMachine.try_shadow_pending_to_expansion = orig
  237| 
  238|     return restore

### scripts.analysis.phase1_resolver_replay_evidence:_load_trend_bias_by_ts  (scripts/analysis/phase1_resolver_replay_evidence.py:381-401)
  381| def _load_trend_bias_by_ts(bar_matrix_path: Path):
  382|     import pyarrow.parquet as pq
  383| 
  384|     if not bar_matrix_path.is_file():
  385|         raise FileNotFoundError(
  386|             f"Phase-1 trend_bias source missing: {bar_matrix_path} "
  387|             "(required for Resolver-TrendBias; do not invent substitutes)"
  388|         )
  389|     table = pq.read_table(bar_matrix_path, columns=["timestamp", "trend_bias", "atr_abs"])
  390|     out: dict[str, float] = {}
  391|     atr_by_ts: dict[str, float] = {}
  392|     for row in table.to_pylist():
  393|         ts = row["timestamp"]
  394|         if hasattr(ts, "strftime"):
  395|             key = ts.strftime("%Y-%m-%d %H:%M:%S")
  396|         else:
  397|             key = str(ts).replace("T", " ").split(".")[0]
  398|         out[key] = float(row["trend_bias"]) if row["trend_bias"] is not None else 0.0
  399|         if row.get("atr_abs"):
  400|             atr_by_ts[key] = float(row["atr_abs"])
  401|     return out, atr_by_ts

### scripts.analysis.phase1_resolver_replay_evidence:_dir_to_long_short  (scripts/analysis/phase1_resolver_replay_evidence.py:178-187)
  178| def _dir_to_long_short(d: Any) -> Optional[str]:
  179|     if d is None:
  180|         return None
  181|     name = d.name if hasattr(d, "name") else str(d)
  182|     name = name.upper()
  183|     if name in ("LONG", "1", "+1"):
  184|         return "LONG"
  185|     if name in ("SHORT", "-1"):
  186|         return "SHORT"
  187|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- scripts.analysis.phase1_resolver_replay_evidence:_tb_to_long_short  scripts/analysis/phase1_resolver_replay_evidence.py:190  `def _tb_to_long_short(tb: Any) -> Optional[str]:`
- scripts.analysis.phase1_resolver_replay_evidence:_net_r  scripts/analysis/phase1_resolver_replay_evidence.py:477  `def _net_r(`
- scripts.analysis.phase1_resolver_replay_evidence:_scoreboard_row  scripts/analysis/phase1_resolver_replay_evidence.py:458  `def _scoreboard_row(`
- scripts.analysis.phase1_resolver_replay_evidence:_call_case  scripts/analysis/phase1_resolver_replay_evidence.py:489  `def _call_case(mem: dict, tb: dict, al: dict) -> dict:`  - Cases A–D on expectancy only (standing contract). None expectancy → treat as not > control.
- scripts.analysis.phase1_resolver_replay_evidence:_print_scoreboard  scripts/analysis/phase1_resolver_replay_evidence.py:898  `def _print_scoreboard(rows: list[dict], run_id: str, case_call: dict) -> None:`
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0150 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0150 (tier D) - root scripts.analysis.phase1_resolver_replay_evidence:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _resolver_create_census_main -> run_resolver_memory_replay -> _load_live_rows -> _install_resolver_memory_capture -> _close_open_create -> _feat_dict_from_row -> _is_missing
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_resolver_replay_evidence:main  (scripts/analysis/phase1_resolver_replay_evidence.py:1005-1299)
 1005| def main() -> int:
 1006|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
 1007|     ap.add_argument("--csv", default=str(_DEFAULT_CSV))
 1008|     ap.add_argument("--instrument", default="XAUUSD")
 1009|     ap.add_argument("--bar-matrix", default=str(_DEFAULT_BAR_MATRIX))
 1010|     ap.add_argument("--run-dir", default=str(_DEFAULT_RUN_DIR))
 1011|     ap.add_argument("--atlas", default=str(_DEFAULT_ATLAS))
 1012|     ap.add_argument("--out-dir", default=str(_OUT_DIR))
 1013|     ap.add_argument(
 1014|         "--legacy-engine-shadow-bt",
 1015|         action="store_true",
 1016|         help="Run the old engine StateMachine SHADOW capture (n=6 object). Not the four-arm.",
 1017|     )
 1018|     ap.add_argument(
 1019|         "--skip-replay",
 1020|         action="store_true",
 1021|         help="Reuse collapses.json if present (legacy engine-shadow debug only).",
 1022|     )
 1023|     ap.add_argument(
 1024|         "--resolver-create-census",
 1025|         action="store_true",
 1026|         help="Count resolver HTF-DISP CREATE on the frozen grain only. No four-arm H20.",
 1027|     )
 1028|     args = ap.parse_args()
 1029| 
 1030|     out_dir = Path(args.out_dir)
 1031|     out_dir.mkdir(parents=True, exist_ok=True)
 1032|     if args.resolver_create_census:
 1033|         return _resolver_create_census_main(args)
 1034|     csv_path = Path(args.csv)
 1035|     if not csv_path.is_file():
 1036|         print(f"BLOCKER: Phase-1 corpus missing at {csv_path}")
 1037|         return 2
 1038|     if not _MANIFEST.is_file():
 1039|         print(f"BLOCKER: SEM-015 cost manifest missing at {_MANIFEST}")
 1040|         return 2
 1041| 
 1042|     try:
 1043|         cost_model = ComponentCostModel.from_manifest(
 1044|             json.loads(_MANIFEST.read_text(encoding="utf-8")),
 1045|             instrument="XAUUSD",
 1046|             source=_MANIFEST.name,
 1047|         )
 1048|     except UnmeasuredCostError as exc:
 1049|         print(f"BLOCKER: SEM-015 cost model unusable — {exc}")
 1050|         return 2
 1051| 
 1052|     if args.legacy_engine_shadow_bt:
 1053|         return _legacy_engine_shadow_main(args, out_dir, csv_path, cost_model)
 1054| 
 1055|     run_id = datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")
 1056|     run_out = out_dir / run_id
 1057|     run_out.mkdir(parents=True, exist_ok=True)
 1058|     print(f"run_id: {run_id}")
 1059|     print("replaying CRTStateResolver over dual-construction LIVE vectors (injection=none)...")
 1060| 
 1061|     collapses, ident = run_resolver_memory_replay(Path(args.run_dir))
 1062|     if ident.get("n_state_mismatch", 0) != 0:
 1063|         print("BLOCKER: resolver replay did not reproduce parquet ontology_state.")
 1064|         print(f"  mismatches={ident['n_state_mismatch']} first={ident.get('first_mismatch')}")
 1065|         (run_out / "replay_identity.json").write_text(
 1066|             json.dumps(ident, indent=2, default=str), encoding="utf-8"
 1067|         )
 1068|         return 2
 1069|     expected_shadow = int(ident.get("expected_resolver_shadow_exp") or 0)
 1070|     if len(collapses) != expected_shadow:
 1071|         print("BLOCKER: captured SHADOW→EXP count != parquet SHADOW→EXP entries.")
 1072|         print(f"  captured={len(collapses)} parquet={expected_shadow}")
 1073|         (run_out / "replay_identity.json").write_text(
 1074|             json.dumps(ident, indent=2, default=str), encoding="utf-8"
 1075|         )
 1076|         return 2
 1077|     print(f"captured resolver SHADOW→EXP: {len(collapses)} (matches parquet)")
 1078| 
 1079|     corpus = load_corpus(csv_path)
 1080|     n_eligible_corpus = max(0, len(corpus) - HORIZON)
 1081| 
 1082|     for ep in collapses:
 1083|         ep["memory_direction_raw"] = _dir_to_long_short(ep.get("pending_displacement_dir"))
 1084|         src = ep.get("pending_dir_source")
 1085|         if ep["memory_direction_raw"] is None:
 1086|             ep["memory_direction"] = None
 1087|             ep["strict_memory_skip"] = "no_pending_displacement_dir"
 1088|         elif src == "trend_bias_fill":
 1089|             ep["memory_direction"] = None
 1090|             ep["strict_memory_skip"] = "trend_bias_fill"
 1091|         else:
 1092|             ep["memory_direction"] = ep["memory_direction_raw"]
 1093|             ep["strict_memory_skip"] = None
 1094|         ep["trendbias_direction"] = _tb_to_long_short(ep.get("trend_bias"))
 1095|         if ep.get("live_atr") is None or (isinstance(ep.get("live_atr"), float) and math.isnan(ep["live_atr"])):
 1096|             ep["live_atr"] = None
 1097| 
 1098|     mem_entries = []
 1099|     for ep in collapses:
 1100|         mem_entries.append(
 1101|             {
 1102|                 "bar_index": ep["bar_index"],
 1103|                 "direction": ep.get("memory_direction"),
 1104|                 "live_atr": ep.get("live_atr"),
 1105|                 "strict_memory_skip": ep.get("strict_memory_skip"),
 1106|             }
 1107|         )
 1108|     # strict_memory already nulled direction; _score_entries will skip no_direction
 1109|     mem_nets, mem_eligible = _score_entries(
 1110|         mem_entries, direction_key="direction", atr_key="live_atr",
 1111|         corpus=corpus, cost_model=cost_model, skip_key="memory_skip",
 1112|     )
 1113|     for src, dst in zip(collapses, mem_entries):
 1114|         src["memory_skip"] = dst.get("memory_skip")
 1115|         src["memory_net_R"] = dst.get("net_R")
 1116| 
 1117|     tb_entries = [
 1118|         {
 1119|             "bar_index": ep["bar_index"],
 1120|             "direction": ep.get("trendbias_direction"),
 1121|             "live_atr": ep.get("live_atr"),
 1122|         }
 1123|         for ep in collapses
 1124|     ]
 1125|     tb_nets, tb_eligible = _score_entries(
 1126|         tb_entries, direction_key="direction", atr_key="live_atr",
 1127|         corpus=corpus, cost_model=cost_model, skip_key="trendbias_skip",
 1128|     )
 1129|     for src, dst in zip(collapses, tb_entries):
 1130|         src["trendbias_skip"] = dst.get("trendbias_skip")
 1131|         src["trendbias_net_R"] = dst.get("net_R")
 1132| 
 1133|     print("scoring Engine-Atlas EXP entries...")
 1134|     engine_entries = _engine_atlas_entries(Path(args.atlas))
 1135|     from_counts: dict[str, int] = {}
 1136|     for e in engine_entries:
 1137|         k = str(e.get("from_state") or "UNKNOWN")
 1138|         from_counts[k] = from_counts.get(k, 0) + 1
 1139|     eng_nets, eng_eligible = _score_entries(
 1140|         engine_entries, direction_key="direction", atr_key="live_atr",
 1141|         corpus=corpus, cost_model=cost_model, skip_key="engine_skip",
 1142|     )
 1143| 
 1144|     atr_by_index: dict[int, float] = {}
 1145|     # Prefer construction live_atr via collapses' sibling: load from engine entries + collapses
 1146|     for e in engine_entries:
 1147|         if e.get("live_atr"):
 1148|             atr_by_index[int(e["bar_index"])] = float(e["live_atr"])
 1149|     for ep in collapses:
 1150|         if ep.get("live_atr"):
 1151|             atr_by_index[int(ep["bar_index"])] = float(ep["live_atr"])
 1152|     # Fill remaining from bar_matrix atr_abs (Always-Long needs every stride bar)
 1153|     try:
 1154|         _trend_by_ts, atr_by_ts = _load_trend_bias_by_ts(Path(args.bar_matrix))
 1155|     except FileNotFoundError as exc:
 1156|         print(f"BLOCKER: {exc}")
 1157|         return 2
 1158|     for i, row in enumerate(corpus):
 1159|         if i in atr_by_index:
 1160|             continue
 1161|         key = row["ts"].strftime("%Y-%m-%d %H:%M:%S")
 1162|         if key in atr_by_ts:
 1163|             atr_by_index[i] = atr_by_ts[key]
 1164| 
 1165|     al_nets: list[float] = []
 1166|     al_universe = 0
 1167|     for i in range(len(corpus)):
 1168|         if (i % STRIDE) != 0:
 1169|             continue
 1170|         al_universe += 1
 1171|         atr = atr_by_index.get(i)
 1172|         if not atr or atr <= 0:
 1173|             continue
 1174|         net = _net_r(corpus, i, "LONG", float(atr), cost_model)
 1175|         if net is None:
 1176|             continue
 1177|         al_nets.append(net)
 1178| 
 1179|     eng_row = _scoreboard_row(
 1180|         "Engine-Atlas", eng_nets, n_universe=n_eligible_corpus, n_eligible=eng_eligible
 1181|     )
 1182|     mem_row = _scoreboard_row(
 1183|         "Resolver-Memory", mem_nets, n_universe=n_eligible_corpus, n_eligible=mem_eligible
 1184|     )
 1185|     tb_row = _scoreboard_row(
 1186|         "Resolver-TrendBias", tb_nets, n_universe=n_eligible_corpus, n_eligible=tb_eligible
 1187|     )
 1188|     al_row = _scoreboard_row(
 1189|         "Always-Long", al_nets, n_universe=n_eligible_corpus, n_eligible=al_universe
 1190|     )
 1191|     al_row["n_stride_universe"] = al_universe
 1192|     case_call = _call_case(mem_row, tb_row, al_row)
 1193|     mem_tb_agree = sum(
 1194|         1
 1195|         for ep in collapses
 1196|         if ep.get("memory_direction")
 1197|         and ep.get("memory_direction") == ep.get("trendbias_direction")
 1198|     )
 1199| 
 1200|     artifact = {
 1201|         "artifact": "phase1_fourarm_replay",
 1202|         "run_id": run_id,
 1203|         "generated_at": datetime.now(timezone.utc).isoformat(),
 1204|         "claim_class": "DESCRIPTIVE_ONLY",
 1205|         "economic_claims_allowed": False,
 1206|         "authority": "none",
 1207|         "standing_contract": {
 1208|             "unit": "ENTRY",
 1209|             "corpus": "Phase-1",
 1210|             "horizon": "H20",
 1211|             "cost": "SEM-015 TIMEOUT",
 1212|             "control": "Always-Long stride H20",
 1213|             "engine_atlas": "EXP entry + atlas direction (mostly DISP→EXP)",
 1214|             "resolver_memory": "SHADOW→EXP + pending_displacement_dir (strict_memory)",
 1215|             "resolver_trendbias": "SHADOW→EXP + trend_bias sign",
 1216|             "coverage": "n_entries / eligible_corpus (never resolver_n / engine_n)",
 1217|             "outputs": ["n", "coverage_pct", "expectancy", "PF", "win_rate"],
 1218|         },
 1219|         "forbidden_work_confirmation": {
 1220|             "continuous_disp_to_expansion_flipped": False,
 1221|             "choch_wired": False,
 1222|             "occupancy_reopened": False,
 1223|             "parity_optimized": False,
 1224|             "april_offsession_reclassified": False,
 1225|             "tv_forensic_as_occupancy_adjudicator": False,
 1226|             "economic_promotion": False,
 1227|             "ui_or_l003_reopen": False,
 1228|         },
 1229|         "provenance": {
 1230|             **_git_provenance(),
 1231|             "csv_path": str(csv_path),
 1232|             "csv_sha256": _sha256_file(csv_path),
 1233|             "bar_matrix": str(args.bar_matrix),
 1234|             "run_dir": str(args.run_dir),
 1235|             "atlas": str(args.atlas),
 1236|             "source_run_id": ident.get("run_id"),
 1237|             "source_config_version": ident.get("config_version"),
 1238|             "source_config_hash": ident.get("config_hash"),
 1239|             "ontology_source": ident.get("ontology_source"),
 1240|             "n_state_mismatch": ident.get("n_state_mismatch"),
 1241|             "n_resolver_errors": ident.get("n_resolver_errors"),
 1242|             "cost_model_provenance": cost_model.provenance(),
 1243|             "config_version": PROD_VERSION,
 1244|             "horizon": HORIZON,
 1245|             "always_long_stride": STRIDE,
 1246|         },
 1247|         "n_eligible_corpus": n_eligible_corpus,
 1248|         "n_resolver_shadow_exp": len(collapses),
 1249|         "n_engine_atlas_exp": len(engine_entries),
 1250|         "engine_from_state_counts": from_counts,
 1251|         "strict_memory_skip_counts": _count_key(collapses, "strict_memory_skip"),
 1252|         "memory_trendbias_dir_agree": mem_tb_agree,
 1253|         "replay_identity": {k: ident[k] for k in ident if k != "expected_resolver_exp_entries" or True},
 1254|         "collapses": collapses,
 1255|         "engine_entries": engine_entries,
 1256|         "scoreboard": {
 1257|             "Engine-Atlas": eng_row,
 1258|             "Resolver-Memory": mem_row,
 1259|             "Resolver-TrendBias": tb_row,
 1260|             "Always-Long": al_row,
 1261|         },
 1262|         "cases_rubric": CASES_RUBRIC,
 1263|         "case_call": case_call,
 1264|     }
 1265|     assert_no_claim_keys(artifact)
 1266| 
 1267|     json_path = run_out / "scoreboard.json"
 1268|     json_path.write_text(json.dumps(artifact, indent=2, default=str), encoding="utf-8")
 1269|     latest_json = out_dir / "scoreboard.LATEST.json"
 1270|     latest_json.write_text(json.dumps(artifact, indent=2, default=str), encoding="utf-8")
 1271|     (run_out / "run_manifest.json").write_text(
 1272|         json.dumps(
 1273|             {
 1274|                 "run_id": run_id,
 1275|                 "artifact": "phase1_fourarm_replay",
 1276|                 "source_run_id": ident.get("run_id"),
 1277|                 "generated_at": artifact["generated_at"],
 1278|                 "economic_claims_allowed": False,
 1279|                 "n_eligible_corpus": n_eligible_corpus,
 1280|                 "scoreboard": artifact["scoreboard"],
 1281|                 "case_call": {"case": case_call["case"]},
 1282|             },
 1283|             indent=2,
 1284|             default=str,
 1285|         ),
 1286|         encoding="utf-8",
 1287|     )
 1288| 
 1289|     md = _render_md(artifact)
 1290|     (run_out / "scoreboard.md").write_text(md, encoding="utf-8")
 1291|     (out_dir / "scoreboard.LATEST.md").write_text(md, encoding="utf-8")
 1292|     _NOTE_PATH.parent.mkdir(parents=True, exist_ok=True)
 1293|     _NOTE_PATH.write_text(md, encoding="utf-8")
 1294| 
 1295|     _print_scoreboard([eng_row, mem_row, tb_row, al_row], run_id, case_call)
 1296|     print(f"JSON: {json_path}")
 1297|     print(f"LATEST: {latest_json}")
 1298|     print(f"NOTE: {_NOTE_PATH}")
 1299|     return 0

### scripts.analysis.phase1_resolver_replay_evidence:_resolver_create_census_main  (scripts/analysis/phase1_resolver_replay_evidence.py:937-1002)
  937| def _resolver_create_census_main(args: argparse.Namespace) -> int:
  938|     """Frozen-grain resolver CREATE count. No four-arm H20. No engine-69 join."""
  939|     run_dir = Path(args.run_dir)
  940|     envelope = _OUT_DIR / "run_20260909_202201"
  941|     envelope.mkdir(parents=True, exist_ok=True)
  942|     print("resolver CREATE census")
  943|     print("source_run_id: run_20260906_013609")
  944|     print("injection: none")
  945|     print("predicate: _force_range_reset kind==htf AND prev==DISPLACEMENT AND shadow_on_htf_displacement_reset")
  946|     print("do_not_join: engine CREATE 69")
  947|     collapses, ident = run_resolver_memory_replay(run_dir)
  948|     if ident.get("n_state_mismatch", 0) != 0:
  949|         print("BLOCKER: resolver replay did not reproduce parquet ontology_state.")
  950|         print(f"  mismatches={ident['n_state_mismatch']} first={ident.get('first_mismatch')}")
  951|         return 2
  952|     expected_shadow_exp = int(ident.get("expected_resolver_shadow_exp") or 0)
  953|     if len(collapses) != expected_shadow_exp:
  954|         print("BLOCKER: captured SHADOW→EXP count != parquet SHADOW→EXP entries.")
  955|         print(f"  captured={len(collapses)} parquet={expected_shadow_exp}")
  956|         return 2
  957|     creates = list(_Capture.creates)
  958|     funnel = _resolver_create_funnel(creates)
  959|     payload = {
  960|         "artifact": "phase1_resolver_create_census",
  961|         "source_run_id": "run_20260906_013609",
  962|         "session_run_id": "run_20260909_202201",
  963|         "generated_at": datetime.now(timezone.utc).isoformat(),
  964|         "claim_class": "DESCRIPTIVE_ONLY",
  965|         "economic_claims_allowed": False,
  966|         "authority": "none",
  967|         "producer": "resolver",
  968|         "predicate": {
  969|             "site": "CRTStateResolver._force_range_reset",
  970|             "kind": "htf",
  971|             "prev": "DISPLACEMENT",
  972|             "shadow_on_htf_displacement_reset": True,
  973|         },
  974|         "injection": "none",
  975|         "do_not_join": ["engine_CREATE_69"],
  976|         "replay_identity": ident,
  977|         "funnel": funnel,
  978|         "n_shadow_exp_collapses": len(collapses),
  979|         "n_shadow_entries_without_open_create": int(
  980|             ident.get("n_shadow_entries_without_open_create") or 0
  981|         ),
  982|         "parquet_resolver_shadow_pending_entries": 47,
  983|         "parquet_resolver_shadow_to_exp": 31,
  984|         "parquet_resolver_shadow_to_range": 16,
  985|         "creates": creates,
  986|     }
  987|     out_path = envelope / "resolver_create_census.json"
  988|     out_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
  989|     print(f"CREATE n={funnel['CREATE']}")
  990|     print(f"funnel={ {k: funnel[k] for k in ('CREATE','EXPIRED_TTL','CLEARED_NON_HTF_RESET','OVERWRITTEN_BY_NEW_MEMORY','SHADOW_PENDING','SHADOW_PENDING_TO_EXPANSION','SHADOW_PENDING_TO_RANGE','UNRESOLVED_AT_EOF')} }")
  991|     print(
  992|         "P(SHADOW|CREATE)=",
  993|         funnel["P_SHADOW_PENDING_given_CREATE"],
  994|         "P(EXP|SHADOW)=",
  995|         funnel["P_EXPANSION_given_SHADOW_PENDING"],
  996|         "P(EXP|CREATE)=",
  997|         funnel["P_EXPANSION_given_CREATE"],
  998|     )
  999|     print(f"SHADOW entries without open CREATE: {payload['n_shadow_entries_without_open_create']}")
 1000|     print(f"SHADOW→EXP collapses: {len(collapses)} (parquet {expected_shadow_exp})")
 1001|     print(f"wrote {out_path}")
 1002|     return 0

### scripts.analysis.phase1_resolver_replay_evidence:run_resolver_memory_replay  (scripts/analysis/phase1_resolver_replay_evidence.py:618-707)
  618| def run_resolver_memory_replay(run_dir: Path) -> tuple[list[dict], dict]:
  619|     """Replay CRTStateResolver over dual-construction LIVE vectors (injection=none)."""
  620|     rows, ident = _load_live_rows(run_dir)
  621|     ontology_source = ident.get("ontology_source") or "configs/formulas/market_crt_states.yaml"
  622|     cfg_path = Path(str(ontology_source))
  623|     if not cfg_path.is_absolute():
  624|         cfg_path = _ROOT / cfg_path
  625| 
  626|     _Capture.collapses = []
  627|     _Capture.replayed_states = []
  628|     _Capture.creates = []
  629|     _Capture.open_create = None
  630|     _Capture.shadow_entries_without_open_create = 0
  631|     restore = _install_resolver_memory_capture()
  632|     n_mismatch = 0
  633|     n_no_feat = 0
  634|     n_err = 0
  635|     first_mismatch = None
  636|     try:
  637|         resolver = CRTStateResolver(instrument="XAUUSD", config_path=cfg_path)
  638|         resolver.reset_memory()
  639|         resolver.reset_counts()
  640|         for row in rows:
  641|             feat = _feat_dict_from_row(row)
  642|             parquet_state = row.get("ontology_state")
  643|             if feat is None:
  644|                 n_no_feat += 1
  645|                 _Capture.replayed_states.append(None)
  646|                 if parquet_state not in (None,):
  647|                     n_mismatch += 1
  648|                     if first_mismatch is None:
  649|                         first_mismatch = {
  650|                             "bar_index": int(row["bar_index"]),
  651|                             "parquet": parquet_state,
  652|                             "replayed": None,
  653|                             "reason": "NO_FEATURES",
  654|                         }
  655|                 continue
  656|             resolver._current_bar = {
  657|                 "bar_index": int(row["bar_index"]),
  658|                 "timestamp": row.get("timestamp"),
  659|                 "live_atr": row.get("engine.live_context.live_atr"),
  660|                 "trend_bias": feat.get("trend_bias"),
  661|                 "htf_id": row.get("htf_candle_id"),
  662|             }
  663|             ts = _parse_ts(row.get("timestamp"))
  664|             htf_id = row.get("htf_candle_id")
  665|             if _is_missing(htf_id):
  666|                 htf_id = None
  667|             else:
  668|                 htf_id = str(htf_id)
  669|             try:
  670|                 state = resolver.resolve(feat, timestamp=ts, htf_id=htf_id)
  671|             except Exception as exc:  # noqa: BLE001 — observation replay; record, do not invent
  672|                 n_err += 1
  673|                 state = None
  674|                 if first_mismatch is None:
  675|                     first_mismatch = {
  676|                         "bar_index": int(row["bar_index"]),
  677|                         "parquet": parquet_state,
  678|                         "replayed": None,
  679|                         "reason": f"RESOLVER_ERROR:{type(exc).__name__}: {exc}",
  680|                     }
  681|             _Capture.replayed_states.append(state)
  682|             if state != parquet_state:
  683|                 n_mismatch += 1
  684|                 if first_mismatch is None:
  685|                     first_mismatch = {
  686|                         "bar_index": int(row["bar_index"]),
  687|                         "parquet": parquet_state,
  688|                         "replayed": state,
  689|                     }
  690|     finally:
  691|         restore()
  692| 
  693|     collapses = list(_Capture.collapses)
  694|     ident["n_live_rows"] = len(rows)
  695|     ident["n_no_features"] = n_no_feat
  696|     ident["n_resolver_errors"] = n_err
  697|     ident["n_state_mismatch"] = n_mismatch
  698|     ident["first_mismatch"] = first_mismatch
  699|     ident["n_captured_shadow_exp"] = len(collapses)
  700|     ident["ontology_source_resolved"] = str(cfg_path)
  701|     if _Capture.open_create is not None:
  702|         _close_open_create("UNRESOLVED_AT_EOF")
  703|     ident["n_resolver_create"] = len(_Capture.creates)
  704|     ident["n_shadow_entries_without_open_create"] = int(
  705|         _Capture.shadow_entries_without_open_create
  706|     )
  707|     return collapses, ident

### scripts.analysis.phase1_resolver_replay_evidence:_load_live_rows  (scripts/analysis/phase1_resolver_replay_evidence.py:568-615)
  568| def _load_live_rows(run_dir: Path) -> tuple[list[dict], dict]:
  569|     from utils.duckdb_query import open_views
  570| 
  571|     cglob = str((run_dir / "XAUUSD_crt_construction.parquet").resolve()).replace("\\", "/")
  572|     bglob = str((run_dir / "XAUUSD_bar_structure.parquet").resolve()).replace("\\", "/")
  573|     cglob = cglob.rstrip("/") + "/**/*.parquet"
  574|     bglob = bglob.rstrip("/") + "/**/*.parquet"
  575|     con = open_views({"crt": cglob, "bar": bglob})
  576|     identity = con.execute(
  577|         "select run_id, config_version, config_hash, ontology_source, corpus_sha256, "
  578|         "count(*) n, count(*) filter (phase = 'LIVE') live "
  579|         "from crt group by 1,2,3,4,5"
  580|     ).fetchdf()
  581|     if identity.empty:
  582|         raise RuntimeError(f"no construction rows in {run_dir}")
  583|     ident = identity.iloc[0].to_dict()
  584|     expected = con.execute(
  585|         """
  586|         with s as (
  587|           select bar_index, ontology_state,
  588|                  lag(ontology_state) over (order by bar_index) as prev
  589|           from crt where phase = 'LIVE'
  590|         )
  591|         select prev, count(*) n
  592|         from s
  593|         where ontology_state = 'EXPANSION' and prev is distinct from ontology_state
  594|         group by 1
  595|         """
  596|     ).fetchdf()
  597|     expected_n = int(expected["n"].sum()) if not expected.empty else 0
  598|     expected_from_shadow = 0
  599|     for rec in expected.to_dict("records"):
  600|         if rec["prev"] == "SHADOW_PENDING":
  601|             expected_from_shadow = int(rec["n"])
  602|     ident["expected_resolver_exp_entries"] = expected_n
  603|     ident["expected_resolver_shadow_exp"] = expected_from_shadow
  604|     df = con.execute(
  605|         """
  606|         SELECT c.*, b.htf_candle_id
  607|         FROM crt c
  608|         LEFT JOIN bar b ON c.bar_index = b.bar_index
  609|         WHERE c.phase = 'LIVE'
  610|         ORDER BY c.bar_index
  611|         """
  612|     ).fetchdf()
  613|     rows = df.to_dict("records")
  614|     con.close()
  615|     return rows, ident

### scripts.analysis.phase1_resolver_replay_evidence:_install_resolver_memory_capture  (scripts/analysis/phase1_resolver_replay_evidence.py:241-378)
  241| def _install_resolver_memory_capture():
  242|     """Snapshot pending_displacement_dir at resolver SHADOW→EXP, before memory clear.
  243| 
  244|     Also records resolver CREATE (HTF reset while DISPLACEMENT) and its
  245|     occupancy outcomes. Additive; four-arm H20 does not consume creates.
  246|     """
  247|     orig_update = CRTStateResolver._update_memory
  248|     orig_force = CRTStateResolver._force_range_reset
  249|     orig_tick = CRTStateResolver._tick_shadow_ttl
  250| 
  251|     def patched_force(self, reason, *, kind):
  252|         prev = self._memory.current_state
  253|         pending_was = bool(self._memory.pending_displacement_active)
  254|         is_create = (
  255|             kind == "htf"
  256|             and prev == "DISPLACEMENT"
  257|             and bool(self._lifecycle.get("shadow_on_htf_displacement_reset"))
  258|         )
  259|         if is_create:
  260|             self._pending_dir_source = getattr(self, "_disp_dir_source", None)
  261|             if _Capture.open_create is not None:
  262|                 _close_open_create("OVERWRITTEN_BY_NEW_MEMORY")
  263|         elif kind in ("gap", "forced") and pending_was:
  264|             _close_open_create("CLEARED_NON_HTF_RESET", extra={"clear_kind": kind})
  265|         result = orig_force(self, reason, kind=kind)
  266|         if is_create:
  267|             bar = getattr(self, "_current_bar", {}) or {}
  268|             d = self._memory.pending_displacement_dir
  269|             _Capture.open_create = {
  270|                 "memory_id": len(_Capture.creates) + 1,
  271|                 "bar_index": bar.get("bar_index"),
  272|                 "candle_index": int(self._memory.candle_index),
  273|                 "timestamp": str(bar.get("timestamp") or ""),
  274|                 "reason": str(reason or ""),
  275|                 "kind": kind,
  276|                 "prev_state": prev,
  277|                 "formed_idx": int(self._memory.pending_displacement_formed_idx),
  278|                 "created_idx": int(self._memory.pending_displacement_created_idx),
  279|                 "pending_dir": d,
  280|                 "ttl_initial": int(self._memory.pending_displacement_ttl),
  281|                 "reached_shadow_pending": False,
  282|                 "outcome": "OPEN",
  283|             }
  284|         return result
  285| 
  286|     def patched_tick(self):
  287|         was = bool(self._memory.pending_displacement_active)
  288|         orig_tick(self)
  289|         if was and not self._memory.pending_displacement_active:
  290|             bar = getattr(self, "_current_bar", {}) or {}
  291|             _close_open_create(
  292|                 "EXPIRED_TTL",
  293|                 extra={
  294|                     "closed_bar_index": bar.get("bar_index"),
  295|                     "closed_candle_index": int(self._memory.candle_index),
  296|                 },
  297|             )
  298| 
  299|     def patched_update(self, resolved, features, timestamp=None):
  300|         prev = self._memory.current_state
  301|         entered = prev != resolved
  302|         if resolved == "SHADOW_PENDING" and entered:
  303|             if _Capture.open_create is None:
  304|                 _Capture.shadow_entries_without_open_create += 1
  305|             else:
  306|                 _Capture.open_create["reached_shadow_pending"] = True
  307|         if resolved == "EXPANSION" and entered and prev == "SHADOW_PENDING":
  308|             bar = getattr(self, "_current_bar", {}) or {}
  309|             _Capture.collapses.append(
  310|                 {
  311|                     "bar_index": bar.get("bar_index"),
  312|                     "candle_index": int(self._memory.candle_index),
  313|                     "timestamp": str(bar.get("timestamp") or timestamp or ""),
  314|                     "pending_displacement_dir": self._memory.pending_displacement_dir,
  315|                     "pending_dir_source": getattr(self, "_pending_dir_source", None),
  316|                     "pending_displacement_formed_idx": (
  317|                         self._memory.pending_displacement_formed_idx
  318|                     ),
  319|                     "pending_displacement_active": bool(
  320|                         self._memory.pending_displacement_active
  321|                     ),
  322|                     "live_atr": bar.get("live_atr"),
  323|                     "trend_bias": bar.get("trend_bias"),
  324|                     "htf_id": bar.get("htf_id"),
  325|                     "action": "RESOLVER_SHADOW_EXP",
  326|                 }
  327|             )
  328|             _close_open_create(
  329|                 "SHADOW_PENDING_TO_EXPANSION",
  330|                 extra={
  331|                     "closed_bar_index": bar.get("bar_index"),
  332|                     "closed_candle_index": int(self._memory.candle_index),
  333|                 },
  334|             )
  335|         if resolved == "RANGE" and entered and prev == "SHADOW_PENDING":
  336|             bar = getattr(self, "_current_bar", {}) or {}
  337|             _close_open_create(
  338|                 "SHADOW_PENDING_TO_RANGE",
  339|                 extra={
  340|                     "closed_bar_index": bar.get("bar_index"),
  341|                     "closed_candle_index": int(self._memory.candle_index),
  342|                 },
  343|             )
  344|         result = orig_update(self, resolved, features, timestamp)
  345|         if resolved == "SWEEP" and entered:
  346|             if self._memory.displacement_direction != 0:
  347|                 self._disp_dir_source = "sweep_geometry"
  348|         if resolved == "DISPLACEMENT" and entered:
  349|             o = features.get("open")
  350|             c = features.get("close")
  351|             try:
  352|                 of = float(o) if o is not None else None
  353|                 cf = float(c) if c is not None else None
  354|             except (TypeError, ValueError):
  355|                 of = cf = None
  356|             if of is not None and cf is not None and cf != of:
  357|                 self._disp_dir_source = "body"
  358|             elif of is not None and cf is not None and cf == of:
  359|                 if getattr(self, "_disp_dir_source", None) != "sweep_geometry":
  360|                     tb = features.get("trend_bias", 0.0) or 0.0
  361|                     try:
  362|                         tbv = float(tb)
  363|                     except (TypeError, ValueError):
  364|                         tbv = 0.0
  365|                     if tbv != 0.0 and self._memory.displacement_direction != 0:
  366|                         self._disp_dir_source = "trend_bias_fill"
  367|         return result
  368| 
  369|     CRTStateResolver._update_memory = patched_update
  370|     CRTStateResolver._force_range_reset = patched_force
  371|     CRTStateResolver._tick_shadow_ttl = patched_tick
  372| 
  373|     def restore():
  374|         CRTStateResolver._update_memory = orig_update
  375|         CRTStateResolver._force_range_reset = orig_force
  376|         CRTStateResolver._tick_shadow_ttl = orig_tick
  377| 
  378|     return restore

### scripts.analysis.phase1_resolver_replay_evidence:_close_open_create  (scripts/analysis/phase1_resolver_replay_evidence.py:146-154)
  146| def _close_open_create(outcome: str, *, extra: dict | None = None) -> None:
  147|     rec = _Capture.open_create
  148|     if rec is None:
  149|         return
  150|     rec["outcome"] = outcome
  151|     if extra:
  152|         rec.update(extra)
  153|     _Capture.creates.append(rec)
  154|     _Capture.open_create = None

### scripts.analysis.phase1_resolver_replay_evidence:_feat_dict_from_row  (scripts/analysis/phase1_resolver_replay_evidence.py:547-565)
  547| def _feat_dict_from_row(row: dict) -> Optional[dict]:
  548|     feat: dict[str, Any] = {}
  549|     n_present = 0
  550|     for k, v in row.items():
  551|         if not k.startswith(_FEAT_PREFIX):
  552|             continue
  553|         name = k[len(_FEAT_PREFIX):]
  554|         if name in _FEAT_SKIP:
  555|             continue
  556|         if _is_missing(v):
  557|             continue
  558|         try:
  559|             feat[name] = float(v)
  560|         except (TypeError, ValueError):
  561|             feat[name] = v
  562|         n_present += 1
  563|     if n_present == 0 or "open" not in feat:
  564|         return None
  565|     return feat

### scripts.analysis.phase1_resolver_replay_evidence:_is_missing  (scripts/analysis/phase1_resolver_replay_evidence.py:434-449)
  434| def _is_missing(v: Any) -> bool:
  435|     if v is None:
  436|         return True
  437|     try:
  438|         if isinstance(v, float) and math.isnan(v):
  439|             return True
  440|     except (TypeError, ValueError):
  441|         pass
  442|     try:
  443|         import pandas as pd
  444| 
  445|         if pd.isna(v):
  446|             return True
  447|     except Exception:
  448|         pass
  449|     return False
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.phase1_resolver_replay_evidence:_legacy_engine_shadow_main  scripts/analysis/phase1_resolver_replay_evidence.py:1311  `def _legacy_engine_shadow_main(args, out_dir: Path, csv_path: Path, cost_model) -> int:`  - Historical n=6 engine-shadow object. Not the authorized four-arm.
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- scripts.analysis.phase1_resolver_replay_evidence:_dir_to_long_short  scripts/analysis/phase1_resolver_replay_evidence.py:178  `def _dir_to_long_short(d: Any) -> Optional[str]:`
- scripts.analysis.phase1_resolver_replay_evidence:_tb_to_long_short  scripts/analysis/phase1_resolver_replay_evidence.py:190  `def _tb_to_long_short(tb: Any) -> Optional[str]:`
- scripts.analysis.phase1_resolver_replay_evidence:_score_entries  scripts/analysis/phase1_resolver_replay_evidence.py:746  `def _score_entries(`
- scripts.analysis.phase1_resolver_replay_evidence:_engine_atlas_entries  scripts/analysis/phase1_resolver_replay_evidence.py:710  `def _engine_atlas_entries(atlas_dir: Path) -> list[dict]:`
- scripts.analysis.phase1_resolver_replay_evidence:_load_trend_bias_by_ts  scripts/analysis/phase1_resolver_replay_evidence.py:381  `def _load_trend_bias_by_ts(bar_matrix_path: Path):`
- scripts.analysis.phase1_resolver_replay_evidence:_net_r  scripts/analysis/phase1_resolver_replay_evidence.py:477  `def _net_r(`
- scripts.analysis.phase1_resolver_replay_evidence:_scoreboard_row  scripts/analysis/phase1_resolver_replay_evidence.py:458  `def _scoreboard_row(`
- scripts.analysis.phase1_resolver_replay_evidence:_call_case  scripts/analysis/phase1_resolver_replay_evidence.py:489  `def _call_case(mem: dict, tb: dict, al: dict) -> dict:`  - Cases A–D on expectancy only (standing contract). None expectancy → treat as not > control.
- scripts.analysis.phase1_resolver_replay_evidence:_git_provenance  scripts/analysis/phase1_resolver_replay_evidence.py:160  `def _git_provenance() -> dict:`
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.provenance[2]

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

