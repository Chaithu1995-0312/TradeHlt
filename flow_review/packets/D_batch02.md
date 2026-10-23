EPIC-86 TIER D batch 02 (wave D1): 2 flows, ~1129 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0282 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0282 (tier D) - root scripts.governance.build_msip1_verification_package:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_freshness_doc -> build_verification_prompt [i] -> run_tests [i]
- Called from: scripts.governance.build_msip1_verification_package:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_msip1_verification_package:build_freshness_doc  (scripts/governance/build_msip1_verification_package.py:933-978)
  933| def build_freshness_doc() -> str:
  934|     return textwrap.dedent(
  935|         f"""\
  936|         # Authority & Freshness Rules (MSIP-1 package)
  937| 
  938|         **Generated:** {STAMP}
  939| 
  940|         Independent verifiers **must** apply these rules. Historical evidence remains in the package
  941|         for lineage, but must not override fresher authorities.
  942| 
  943|         ## Precedence (high → low) within this package
  944| 
  945|         1. **Executable production code** in `02_feature_authority/` and `04_crt_runtime/`
  946|         2. **Active config / WHO registry:** `ACTIVE_VERSION`, `v2_multi_2026_04.json`, `active_models.yaml`
  947|         3. **Closure authorities:** `closure_authority_index.json` → named authoritative artifacts
  948|         4. **Dated governance evidence 2026-07-11+** (lineage census body, feature-code closure, surface audit, FC1-A)
  949|         5. **Certification ledger / DAG layers / M15 census** (descriptive; grants no production authority)
  950|         6. **Historical 2026-07-10 fc05 / phase1 / feature_contract_v1** — useful history; **superseded where noted**
  951|         7. **feature_surface_query.py** — join/aggregation only
  952|         8. **MSIP design docs** — proposed; not repository truth until verified + implemented
  953| 
  954|         ## Explicit supersessions
  955| 
  956|         | Topic | Stale risk | Current authority in package |
  957|         |---|---|---|
  958|         | Swing / structure PIT | fc05 dependency graph may say LEAKING / inherited lookahead for double_sweep family | FC1-A contract + `causal_structure.py` + `feature_pipeline.py` causal publication + `test_fc1a_swing_causal.py` |
  959|         | CRT emission names retest/disp | pre-CH-002 cache keys `retest_depth`/`disp_strength` confusion | `crt_closure_report.md` CH-002 + crt_engine_v2 emission of `displacement_retrace` / `displacement_atr_ratio` |
  960|         | Feature contract v1 | may predate later separations | Use identity registry + ontology + pipeline; contract is HISTORICAL |
  961|         | Consumer manifest 2026-07-10 | may lag M9–M15 certifications | Prefer later certification notes / M15 census for known encoding debts |
  962|         | LATEST pointers | always resolve to dated body + verify sha256 | `feature_38_lineage_census-2026-07-11.json`, `feature_dag_layers-2026-07-14.json` |
  963| 
  964|         ## Non-transitive closure (mandatory)
  965| 
  966|         From `closure_authority_index.json`:
  967| 
  968|         - CRT CLOSED does **not** close Gaussian/ZoneGate/RR/BitNet/TradeNet or Feature Query Surface.
  969|         - CANONICAL_FEATURE_CODE_SURFACE CLOSED does **not** authorize model enablement or economic claims.
  970|         - Feature Query Surface AUTHORITY_ACTIVE does **not** close producers/consumers/models.
  971| 
  972|         MSIP must not be declared CLOSED by inheritance from any of the above.
  973| 
  974|         ## Economic evidence ban
  975| 
  976|         Backtest PnL, expectancy, and strategy performance are **out of scope** for MSIP-1 verification.
  977|         """
  978|     )

### scripts.governance.build_msip1_verification_package:build_verification_prompt  (scripts/governance/build_msip1_verification_package.py:807-930)
  807| def build_verification_prompt() -> str:
  808|     return textwrap.dedent(
  809|         f"""\
  810|         # MSIP-1 Verification Prompt (IDENTICAL for every LLM)
  811| 
  812|         **Generated:** {STAMP}  
  813|         **Role:** Independent verifier. You receive only the frozen `msip_1_verification_package/`.  
  814|         **You do not have the full repository.** Do not invent files outside the package.
  815| 
  816|         ---
  817| 
  818|         ## Mission
  819| 
  820|         Verify the proposed Market-State Interpretation Program (MSIP-1) against repository evidence in this package.
  821| 
  822|         Answer exactly these four questions:
  823| 
  824|         1. **What is the proposed design?**
  825|         2. **What does the repository actually do?**
  826|         3. **Where do they contradict?**
  827|         4. **Is there enough evidence to declare the design verified and ready for implementation?**
  828| 
  829|         Final verdict must be one of:
  830| 
  831|         - `MSIP-1 VERIFIED`
  832|         - `MSIP-1 VERIFIED WITH BLOCKERS`
  833|         - `MSIP-1 REJECTED`
  834| 
  835|         ---
  836| 
  837|         ## Hard rules
  838| 
  839|         1. **No majority voting.** Even if you know other models might agree, each claim needs evidence labels.
  840|         2. Every material claim must be labeled:
  841|            - `PROVEN_BY_EXECUTABLE_EVIDENCE`
  842|            - `PROVEN_BY_AUTHORITATIVE_ARTIFACT`
  843|            - `CONTRADICTED`
  844|            - `UNKNOWN`
  845|            - `DESIGN_DECISION_REQUIRED`
  846|         3. **Non-transitive closure:**  
  847|            - CRT CLOSED ≠ EngineRunner / DecisionEngine / live SM closed  
  848|            - CANONICAL_FEATURE_CODE_SURFACE CLOSED ≠ model reuse authorized  
  849|            - Feature Query Surface AUTHORITY_ACTIVE ≠ producer/consumer/model closed  
  850|            Read `01_governance/closure_authority_index.json`.
  851|         4. **Freshness / supersession:**  
  852|            Read `00_manifest/AUTHORITY_FRESHNESS.md` before trusting historical fc05 graphs or contracts.  
  853|            When historical and later artifacts conflict, the later authority wins **only if** the freshness doc says so.
  854|         5. **feature_surface_query.py** is a join tool. Prefer underlying authoritative artifacts for conclusions.
  855|         6. **crt_feature_builder.py** is included to be classified — do not assume it is active production authority.
  856|         7. Do not use economic/backtest PnL as MSIP verification evidence.
  857|         8. Open questions in `06_design/MSIP-1_OPEN_QUESTIONS.json` are **not decided**. Label any use of them `DESIGN_DECISION_REQUIRED`.
  858|         9. Do not propose production code changes in the verification response (recommendations only).
  859| 
  860|         ---
  861| 
  862|         ## Required reading order
  863| 
  864|         1. `00_manifest/MSIP-1_SOURCE_MANIFEST.json` (integrity)
  865|         2. `00_manifest/AUTHORITY_FRESHNESS.md`
  866|         3. `00_manifest/MSIP-1_DESIGN_CONTRACT.md` and `06_design/*`
  867|         4. `01_governance/closure_authority_index.json` + `CLAUDE.md` (doctrine sections)
  868|         5. Feature authority (`02_feature_authority/`)
  869|         6. Feature evidence (`03_feature_evidence/`) — note historical vs current
  870|         7. CRT runtime (`04_crt_runtime/`) + CRT baseline extract
  871|         8. Tests + `05_tests/TEST_EXECUTION_REPORT.json`
  872| 
  873|         ---
  874| 
  875|         ## Required output format
  876| 
  877|         ```markdown
  878|         # MSIP-1 Verification — <MODEL_NAME>
  879| 
  880|         ## 1. Proposed design (summary)
  881|         ...
  882| 
  883|         ## 2. Repository actual behavior (summary)
  884|         ...
  885| 
  886|         ## 3. Contradictions and frictions
  887|         | ID | Design claim | Repo evidence | Label | Notes |
  888|         |---|---|---|---|---|
  889| 
  890|         ## 4. Claim matrix (material)
  891|         | Claim | Label | Evidence paths |
  892|         |---|---|---|
  893| 
  894|         ## 5. Open questions used / remaining
  895|         ...
  896| 
  897|         ## 6. Blockers (if any)
  898|         ...
  899| 
  900|         ## 7. Verdict
  901|         MSIP-1 VERIFIED | MSIP-1 VERIFIED WITH BLOCKERS | MSIP-1 REJECTED
  902| 
  903|         ## 8. Confidence and unknowns
  904|         ...
  905|         ```
  906| 
  907|         Store your full response unchanged under:
  908| 
  909|         `07_llm_responses/<MODEL_NAME>_<UTC_DATE>.md`
  910| 
  911|         ---
  912| 
  913|         ## Integrity check before you start
  914| 
  915|         Confirm you can see:
  916| 
  917|         - design contract
  918|         - source manifest with SHA256 list
  919|         - feature_schema.py
  920|         - feature_38_lineage_census-2026-07-11.json (not only LATEST pointer)
  921|         - canonical_feature_code_surface_closure-2026-07-11.md
  922|         - feature_surface_closure_audit-2026-07-11.json
  923|         - crt_closure_report.md
  924|         - crt_config_reachability.json
  925|         - state_contract*.py / state_topology.py / active_models.yaml
  926|         - test execution report
  927| 
  928|         If any required file is missing, verdict = `MSIP-1 REJECTED` with reason `INCOMPLETE_PACKAGE`.
  929|         """
  930|     )

### scripts.governance.build_msip1_verification_package:run_tests  (scripts/governance/build_msip1_verification_package.py:981-1064)
  981| def run_tests() -> dict:
  982|     """Run mechanical test subset; return structured report."""
  983|     test_files = [
  984|         "tests/test_candle_math.py",
  985|         "tests/test_derived_math.py",
  986|         "tests/test_crt_state_invariants.py",
  987|         "tests/test_fc1a_swing_causal.py",
  988|         "tests/test_fm_resolution_phase2.py",
  989|         "tests/test_feature_lineage.py",
  990|         "tests/test_feature_surface_query.py",
  991|         "tests/test_closure_authority_index.py",
  992|         "tests/test_crt_adversarial_closure.py",
  993|         "tests/test_state_contracts.py",
  994|         "tests/test_state_topology_phase.py",
  995|     ]
  996|     # filter to existing
  997|     existing = [t for t in test_files if (ROOT / t).exists()]
  998|     missing = [t for t in test_files if not (ROOT / t).exists()]
  999| 
 1000|     cmd = [
 1001|         PY, "-m", "pytest",
 1002|         *existing,
 1003|         "-q", "--tb=no",
 1004|     ]
 1005|     env = os.environ.copy()
 1006|     env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
 1007| 
 1008|     started = datetime.now(timezone.utc).isoformat()
 1009|     try:
 1010|         r = subprocess.run(
 1011|             cmd,
 1012|             cwd=str(ROOT),
 1013|             capture_output=True,
 1014|             text=True,
 1015|             encoding="utf-8",
 1016|             errors="replace",
 1017|             env=env,
 1018|             timeout=600,
 1019|         )
 1020|         out = (r.stdout or "") + "\n" + (r.stderr or "")
 1021|         code = r.returncode
 1022|     except subprocess.TimeoutExpired as e:
 1023|         out = (e.stdout or "") + "\n" + (e.stderr or "") + "\nTIMEOUT"
 1024|         code = -1
 1025|     ended = datetime.now(timezone.utc).isoformat()
 1026| 
 1027|     # parse pytest short summary
 1028|     passed = failed = skipped = errors = None
 1029|     import re
 1030|     m = re.search(r"(\d+) passed", out)
 1031|     if m:
 1032|         passed = int(m.group(1))
 1033|     m = re.search(r"(\d+) failed", out)
 1034|     if m:
 1035|         failed = int(m.group(1))
 1036|     m = re.search(r"(\d+) skipped", out)
 1037|     if m:
 1038|         skipped = int(m.group(1))
 1039|     m = re.search(r"(\d+) error", out)
 1040|     if m:
 1041|         errors = int(m.group(1))
 1042| 
 1043|     report = {
 1044|         "_doc": "MSIP-1 mechanical test execution report",
 1045|         "started_at": started,
 1046|         "ended_at": ended,
 1047|         "commit_sha": git_commit(),
 1048|         "branch": git_branch(),
 1049|         "python": sys.version,
 1050|         "command": cmd,
 1051|         "exit_code": code,
 1052|         "tests_requested": test_files,
 1053|         "tests_existing": existing,
 1054|         "tests_missing": missing,
 1055|         "counts": {
 1056|             "passed": passed,
 1057|             "failed": failed,
 1058|             "skipped": skipped,
 1059|             "errors": errors,
 1060|         },
 1061|         "stdout_stderr_tail": out[-12000:],
 1062|         "full_output_path": "05_tests/TEST_EXECUTION_OUTPUT.txt",
 1063|     }
 1064|     return report, out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_msip1_verification_package:git_commit  scripts/governance/build_msip1_verification_package.py:41  `def git_commit() -> str:`
- scripts.governance.build_msip1_verification_package:git_branch  scripts/governance/build_msip1_verification_package.py:55  `def git_branch() -> str:`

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


============================== PACKET D-0283#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0283#1/2 (tier D) - root scripts.governance.build_msip1_verification_package:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> git_commit -> git_branch -> copy_file -> sha256_file -> extract_crt_baseline -> build_design_docs -> write_text
- Called from: scripts.governance.build_msip1_verification_package:run_tests

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_msip1_verification_package:build_design_docs  (scripts/governance/build_msip1_verification_package.py:283-804)  [WINDOW 283-632 of a 522-line function: names defined above line 283 are out of view - list them under Need to see, do not guess]
  283| def build_design_docs(crt_baseline: dict) -> None:
  284|     design_dir = PKG / "06_design"
  285|     design_dir.mkdir(parents=True, exist_ok=True)
  286| 
  287|     # OPEN QUESTIONS first (feeds contract)
  288|     open_q = {
  289|         "_doc": "Unresolved MSIP-1 design questions. LLMs must NOT treat these as decided.",
  290|         "generated_at": STAMP,
  291|         "questions": [
  292|             {
  293|                 "id": "OQ-001",
  294|                 "question": "Is MSIP a pure observation/sidecar layer, or does it eventually replace CRT as the interpretation authority?",
  295|                 "status": "OPEN",
  296|                 "default_assumption_forbidden": True,
  297|             },
  298|             {
  299|                 "id": "OQ-002",
  300|                 "question": "Does MarketStateVector include CRT state as a first-class dimension, or only non-CRT dimensions (session, vol regime, structure, liquidity)?",
  301|                 "status": "OPEN",
  302|             },
  303|             {
  304|                 "id": "OQ-003",
  305|                 "question": "Are MSIP dimensions allowed to introduce new formulas, or must they only compose already-certified FM identities?",
  306|                 "status": "OPEN_WITH_BIAS",
  307|                 "bias": "config-first + ontology-first: prefer compose certified FMs; new formulas require FM registration first",
  308|             },
  309|             {
  310|                 "id": "OQ-004",
  311|                 "question": "What is the publication cadence — same-bar as FeaturePipeline, event-gated like CRT, or multi-timeframe?",
  312|                 "status": "OPEN",
  313|             },
  314|             {
  315|                 "id": "OQ-005",
  316|                 "question": "Does MSIP bind into EngineRunner / DecisionEngine in phase 1, or remain shadow/telemetry only?",
  317|                 "status": "OPEN_WITH_BIAS",
  318|                 "bias": "shadow/telemetry first; production binding requires Authority Ladder evidence (ΔG001)",
  319|             },
  320|             {
  321|                 "id": "OQ-006",
  322|                 "question": "How are known consumer encoding debts (session 0/1/2 vs SESSION_MAP; trend_strength_z name collision; volatility_regime int8 vs s05 strings) handled before MSIP activation?",
  323|                 "status": "OPEN",
  324|                 "related_evidence": "docs/governance/feature_completion_alignment_census-2026-07-14.json",
  325|             },
  326|             {
  327|                 "id": "OQ-007",
  328|                 "question": "Is visual validation (charts/overlays) in-scope for MSIP-1 implementation gate, or deferred?",
  329|                 "status": "OPEN",
  330|             },
  331|             {
  332|                 "id": "OQ-008",
  333|                 "question": "What is the MSIP config section name and ownership relative to crt_engine / engine_runner / fusion?",
  334|                 "status": "OPEN",
  335|             },
  336|         ],
  337|     }
  338|     (design_dir / "MSIP-1_OPEN_QUESTIONS.json").write_text(
  339|         json.dumps(open_q, indent=2) + "\n", encoding="utf-8"
  340|     )
  341| 
  342|     state_dim = {
  343|         "_doc": "Proposed MSIP state-dimension matrix (UNDER VERIFICATION — not implemented).",
  344|         "generated_at": STAMP,
  345|         "vector_name": "MarketStateVector",
  346|         "status": "PROPOSED",
  347|         "dimensions": [
  348|             {
  349|                 "dimension_id": "MSD-STRUCTURE",
  350|                 "name": "structure_state",
  351|                 "semantic": "Swing/structure regime: range vs break vs sweep presence",
  352|                 "candidate_features": ["swing_high", "swing_low", "higher_high", "lower_low", "break_of_structure", "liquidity_sweep", "sweep_detected", "double_sweep"],
  353|                 "candidate_fm": ["FM-045", "FM-046"],
  354|                 "output_type": "categorical_or_int_code",
  355|                 "config_semantics": "thresholds for structure significance if any — config-owned",
  356|                 "proposed_consumers": ["telemetry", "research", "optional CRT shadow"],
  357|                 "depends_on_crt": False,
  358|                 "notes": "Must respect FC1-A causal swing publication; do not use historical LEAKING labels from fc05 graph as current truth",
  359|             },
  360|             {
  361|                 "dimension_id": "MSD-LIQUIDITY",
  362|                 "name": "liquidity_state",
  363|                 "semantic": "Distance/pressure relative to structural levels",
  364|                 "candidate_features": ["liquidity_distance", "liquidity_pressure_score", "liquidity_sweep"],
  365|                 "candidate_fm": ["FM-025", "FM-026"],
  366|                 "output_type": "float_and_or_tercile",
  367|                 "config_semantics": "optional banding thresholds",
  368|                 "proposed_consumers": ["telemetry", "research"],
  369|                 "depends_on_crt": False,
  370|                 "notes": "FM-025 has UNRESOLVED provenance debt (M6R); FM-026 independently discharged (M7V)",
  371|             },
  372|             {
  373|                 "dimension_id": "MSD-VOLATILITY",
  374|                 "name": "volatility_state",
  375|                 "semantic": "Canonical volatility_regime int8 tercile of absolute ATR14",
  376|                 "candidate_features": ["volatility_regime", "atr", "true_range", "volatility_ratio"],
  377|                 "candidate_fm": ["FM-041", "FM-040", "FM-024"],
  378|                 "output_type": "int8_{0,1,2}",
  379|                 "config_semantics": "window/edges currently structural in pipeline; externalization is design decision",
  380|                 "proposed_consumers": ["telemetry", "research", "NOT s05 string without adapter"],
  381|                 "depends_on_crt": False,
  382|                 "notes": "Consumer debt: s05_grid string TRENDING vs int8",
  383|             },
  384|             {
  385|                 "dimension_id": "MSD-SESSION",
  386|                 "name": "session_state",
  387|                 "semantic": "Canonical pipeline session int8 Asia=0/London=1/NY=2",
  388|                 "candidate_features": ["session", "hour_of_day"],
  389|                 "candidate_fm": [],
  390|                 "output_type": "int8_{0,1,2}",
  391|                 "config_semantics": "hour boundaries currently pipeline-hardcoded; externalization is design decision",
  392|                 "proposed_consumers": ["telemetry", "research", "CRT allowed_sessions only via explicit adapter"],
  393|                 "depends_on_crt": False,
  394|                 "notes": "Encoding debts vs SESSION_MAP/dashboard/CRT strings — must not silently unify",
  395|             },
  396|             {
  397|                 "dimension_id": "MSD-TREND",
  398|                 "name": "trend_state",
  399|                 "semantic": "Canonical trend_strength_z nested rolling + optional trend_bias sign",
  400|                 "candidate_features": ["trend_strength_z", "trend_bias", "ema_fast", "ema_slow"],
  401|                 "candidate_fm": ["FM-043", "FM-044"],
  402|                 "output_type": "signed_float_plus_sign",
  403|                 "config_semantics": "windows currently structural",
  404|                 "proposed_consumers": ["telemetry", "research"],
  405|                 "depends_on_crt": False,
  406|                 "notes": "NAME COLLISION: dual_engine local trend_strength_z = abs(ema_spread) — different quantity",
  407|             },
  408|             {
  409|                 "dimension_id": "MSD-CRT_PHASE",
  410|                 "name": "crt_phase",
  411|                 "semantic": "Optional CRTState projection into MarketStateVector",
  412|                 "candidate_features": [],
  413|                 "candidate_fm": ["FM-010", "FM-027", "FM-028"],
  414|                 "output_type": "enum_9_states",
  415|                 "config_semantics": "owned by crt_engine / active_models state_contracts — MSIP MUST NOT fork",
  416|                 "proposed_consumers": ["telemetry", "research", "shadow co-display"],
  417|                 "depends_on_crt": True,
  418|                 "notes": "OQ-002 unresolved; if included, MSIP is a reader of CRT, not a second SM",
  419|             },
  420|             {
  421|                 "dimension_id": "MSD-SETUP_QUALITY",
  422|                 "name": "setup_quality",
  423|                 "semantic": "Optional composite of body_ratio / retest_depth / disp metrics at event bars",
  424|                 "candidate_features": ["body_ratio", "retest_depth", "disp_strength", "displacement_retrace", "displacement_atr_ratio"],
  425|                 "candidate_fm": ["FM-010", "FM-021", "FM-020", "FM-027", "FM-028"],
  426|                 "output_type": "float_or_tier",
  427|                 "config_semantics": "weights/thresholds config-owned if introduced",
  428|                 "proposed_consumers": ["research", "shadow only until Authority Ladder"],
  429|                 "depends_on_crt": "partial",
  430|                 "notes": "FM-021 is gated composition; FM-027 is CRT-cache identity — do not collapse names",
  431|             },
  432|         ],
  433|         "non_dimensions": [
  434|             "Economic expectancy / PnL",
  435|             "Order placement authority",
  436|             "Model training labels without re-derive",
  437|         ],
  438|     }
  439|     (design_dir / "MSIP-1_STATE_DIMENSION_MATRIX.json").write_text(
  440|         json.dumps(state_dim, indent=2) + "\n", encoding="utf-8"
  441|     )
  442| 
  443|     (design_dir / "MSIP-1_CRT_STATE_BASELINE.json").write_text(
  444|         json.dumps(crt_baseline, indent=2) + "\n", encoding="utf-8"
  445|     )
  446| 
  447|     config_own = {
  448|         "_doc": "Proposed MSIP config ownership matrix (UNDER VERIFICATION).",
  449|         "generated_at": STAMP,
  450|         "doctrine": "Config-first: BEHAVIORAL knobs externalized via strict _require / from_prod_config; STRUCTURAL frozen in code",
  451|         "parameters": [
  452|             {
  453|                 "param": "msip.enabled",
  454|                 "current_owner": "NONE (not implemented)",
  455|                 "proposed_owner": "configs/production/*.json top-level section msip",
  456|                 "class": "BEHAVIORAL",
  457|                 "default_policy": "fail-closed if section present but incomplete; absent section = feature off",
  458|             },
  459|             {
  460|                 "param": "msip.dimensions.*.enabled",
  461|                 "current_owner": "NONE",
  462|                 "proposed_owner": "msip section",
  463|                 "class": "BEHAVIORAL",
  464|             },
  465|             {
  466|                 "param": "msip.session.encoding",
  467|                 "current_owner": "FeaturePipeline hardcoded piecewise hours",
  468|                 "proposed_owner": "UNDECIDED (OQ-006) — do not silently change pipeline identity",
  469|                 "class": "STRUCTURAL_OR_BEHAVIORAL",
  470|             },
  471|             {
  472|                 "param": "msip.volatility_regime.*",
  473|                 "current_owner": "FeaturePipeline (window 200, edges 0.33/0.66)",
  474|                 "proposed_owner": "UNDECIDED — currently structural in pipeline",
  475|                 "class": "STRUCTURAL_TODAY",
  476|             },
  477|             {
  478|                 "param": "crt_engine.* thresholds",
  479|                 "current_owner": "configs/production + CRTConfig / active_models state_contracts",
  480|                 "proposed_owner": "REMAINS crt_engine — MSIP must not duplicate",
  481|                 "class": "EXISTING_AUTHORITY",
  482|             },
  483|             {
  484|                 "param": "msip.shadow_only",
  485|                 "current_owner": "NONE",
  486|                 "proposed_owner": "msip section",
  487|                 "class": "BEHAVIORAL",
  488|                 "bias": "true until Authority Ladder promotion",
  489|             },
  490|             {
  491|                 "param": "msip.consumer_adapters.session_map",
  492|                 "current_owner": "NONE",
  493|                 "proposed_owner": "msip.adapters or separate encoding registry",
  494|                 "class": "BEHAVIORAL",
  495|                 "purpose": "map foreign encodings without mutating canonical session",
  496|             },
  497|         ],
  498|     }
  499|     (design_dir / "MSIP-1_CONFIG_OWNERSHIP_MATRIX.json").write_text(
  500|         json.dumps(config_own, indent=2) + "\n", encoding="utf-8"
  501|     )
  502| 
  503|     consumer_impact = {
  504|         "_doc": "MSIP consumer impact matrix (UNDER VERIFICATION — proposed).",
  505|         "generated_at": STAMP,
  506|         "consumers": [
  507|             {
  508|                 "consumer": "CRTEngine (crt_engine_v2)",
  509|                 "impact": "NONE in phase-1 if MSIP is sidecar; READ-ONLY if MSD-CRT_PHASE included",
  510|                 "mutation_surface": "none (forbidden without CRT reopen)",
  511|                 "risk": "name collision if MSIP redefines CRT semantics",
  512|             },
  513|             {
  514|                 "consumer": "EngineRunner",
  515|                 "impact": "NONE until explicit wire; must not auto-bind",
  516|                 "mutation_surface": "future optional consume MarketStateVector",
  517|                 "risk": "premature authority without ΔG001",
  518|             },
  519|             {
  520|                 "consumer": "FeaturePipeline",
  521|                 "impact": "READ — MSIP consumes pipeline outputs; should not re-implement math",
  522|                 "mutation_surface": "none preferred",
  523|                 "risk": "duplicate formula math (forbidden by construction protocol)",
  524|             },
  525|             {
  526|                 "consumer": "Models (Gaussian/BitNet/TradeNet/RR)",
  527|                 "impact": "NONE — feature-surface CLOSED does not authorize model reuse",
  528|                 "mutation_surface": "none in MSIP-1",
  529|                 "risk": "false authorization from closure confusion",
  530|             },
  531|             {
  532|                 "consumer": "Backtest / live",
  533|                 "impact": "shadow telemetry only unless approved",
  534|                 "mutation_surface": "optional journal fields",
  535|                 "risk": "lookahead if multi-TF dimensions introduced carelessly",
  536|             },
  537|             {
  538|                 "consumer": "Research / interpreters",
  539|                 "impact": "PRIMARY early consumer of MarketStateVector",
  540|                 "mutation_surface": "research packages only",
  541|                 "risk": "overclaiming economic edge from descriptive states",
  542|             },
  543|             {
  544|                 "consumer": "Telemetry / dashboard",
  545|                 "impact": "visual validation surface (OQ-007)",
  546|                 "mutation_surface": "UI labels — must use canonical encodings",
  547|                 "risk": "session label permutation debt",
  548|             },
  549|             {
  550|                 "consumer": "crt_feature_builder",
  551|                 "impact": "NONE — stale secondary surface; do not treat as MSIP authority",
  552|                 "mutation_surface": "none",
  553|                 "risk": "mistaken for active producer",
  554|             },
  555|         ],
  556|     }
  557|     (design_dir / "MSIP-1_CONSUMER_IMPACT_MATRIX.json").write_text(
  558|         json.dumps(consumer_impact, indent=2) + "\n", encoding="utf-8"
  559|     )
  560| 
  561|     contract = textwrap.dedent(
  562|         f"""\
  563|         # MSIP-1 Design Contract — Market-State Interpretation Program
  564| 
  565|         **Status:** PROPOSED UNDER VERIFICATION (not implemented; not authorized)  
  566|         **Package generated:** {STAMP}  
  567|         **Repository commit (at package build):** see `00_manifest/MSIP-1_SOURCE_MANIFEST.json`  
  568|         **Authority:** research/governance design under multi-LLM verification only  
  569|         **Does NOT grant:** production wiring, model enablement, economic claims, CRT reopen, feature formula changes
  570| 
  571|         ---
  572| 
  573|         ## 0. Purpose of this document
  574| 
  575|         This contract freezes the **proposed** MSIP-1 design for independent verification. Verifiers must answer:
  576| 
  577|         1. What is the proposed design?
  578|         2. What does the repository actually do?
  579|         3. Where do they contradict?
  580|         4. Is there enough evidence to declare the design verified and ready for implementation?
  581| 
  582|         Evidence labels for every material claim:
  583| 
  584|         | Label | Meaning |
  585|         |---|---|
  586|         | `PROVEN_BY_EXECUTABLE_EVIDENCE` | Demonstrated by code + tests |
  587|         | `PROVEN_BY_AUTHORITATIVE_ARTIFACT` | Demonstrated by named authority doc/config |
  588|         | `CONTRADICTED` | Design conflicts with executable or authority |
  589|         | `UNKNOWN` | Insufficient evidence in package |
  590|         | `DESIGN_DECISION_REQUIRED` | Open question; not silently fillable |
  591| 
  592|         **Do not majority-vote.** Five LLMs agreeing on a false claim remains false.
  593| 
  594|         ---
  595| 
  596|         ## 1. Problem statement
  597| 
  598|         The repository already has:
  599| 
  600|         - a **feature math surface** (ontology → registry → pipeline/derived_math/candle_math) with identity certification progress and a CLOSED **canonical feature code surface** boundary;
  601|         - a **CRT interpretation state machine** (9 states) that is **CLOSED** for OHLCV → `TRADE_OPENED`;
  602|         - multiple **consumers** (EngineRunner, models, backtest, research, dashboards) with known encoding/name collisions.
  603| 
  604|         Missing is a **governed, config-first interpretation layer** that composes certified market features into a stable **MarketStateVector** for observation/research/shadow use **without**:
  605| 
  606|         - re-deriving feature math locally,
  607|         - forking CRT transitions,
  608|         - claiming model or economic authority from upstream closure.
  609| 
  610|         MSIP-1 is that proposed layer.
  611| 
  612|         ---
  613| 
  614|         ## 2. Proposed architecture
  615| 
  616|         ```text
  617|         OHLCV
  618|           → FeaturePipeline / candle_math / derived_math   (FEATURE AUTHORITY — existing)
  619|           → (optional) CRTEngine state machine             (CRT AUTHORITY — existing, CLOSED)
  620|           → MarketStateInterpreter (NEW, proposed)         (MSIP — compose, not invent math)
  621|                 → MarketStateVector
  622|                 → shadow telemetry / research consumers
  623|                 → (FUTURE, gated) production consumers
  624|         ```
  625| 
  626|         ### 2.1 MarketStateVector
  627| 
  628|         A structured, versioned interpretation object with named dimensions (see
  629|         `MSIP-1_STATE_DIMENSION_MATRIX.json`):
  630| 
  631|         - `structure_state`
  632|         - `liquidity_state`
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_msip1_verification_package:build_freshness_doc  scripts/governance/build_msip1_verification_package.py:933  `def build_freshness_doc() -> str:`
- scripts.governance.build_msip1_verification_package:build_verification_prompt  scripts/governance/build_msip1_verification_package.py:807  `def build_verification_prompt() -> str:`
- scripts.governance.build_msip1_verification_package:run_tests  scripts/governance/build_msip1_verification_package.py:981  `def run_tests() -> dict:`  - Run mechanical test subset; return structured report.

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


============================== PACKET D-0283#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0283#2/2 (tier D) - root scripts.governance.build_msip1_verification_package:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> git_commit -> git_branch -> copy_file -> sha256_file -> extract_crt_baseline -> build_design_docs -> write_text
- Called from: scripts.governance.build_msip1_verification_package:run_tests

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_msip1_verification_package:build_design_docs  (scripts/governance/build_msip1_verification_package.py:283-804)  [WINDOW 603-804 of a 522-line function: names defined above line 603 are out of view - list them under Need to see, do not guess]
  283| def build_design_docs(crt_baseline: dict) -> None:
  284|     design_dir = PKG / "06_design"
  285|     design_dir.mkdir(parents=True, exist_ok=True)
  286| 
  287|     # OPEN QUESTIONS first (feeds contract)
  288|     open_q = {
  289|         "_doc": "Unresolved MSIP-1 design questions. LLMs must NOT treat these as decided.",
  ...
  603| 
  604|         Missing is a **governed, config-first interpretation layer** that composes certified market features into a stable **MarketStateVector** for observation/research/shadow use **without**:
  605| 
  606|         - re-deriving feature math locally,
  607|         - forking CRT transitions,
  608|         - claiming model or economic authority from upstream closure.
  609| 
  610|         MSIP-1 is that proposed layer.
  611| 
  612|         ---
  613| 
  614|         ## 2. Proposed architecture
  615| 
  616|         ```text
  617|         OHLCV
  618|           → FeaturePipeline / candle_math / derived_math   (FEATURE AUTHORITY — existing)
  619|           → (optional) CRTEngine state machine             (CRT AUTHORITY — existing, CLOSED)
  620|           → MarketStateInterpreter (NEW, proposed)         (MSIP — compose, not invent math)
  621|                 → MarketStateVector
  622|                 → shadow telemetry / research consumers
  623|                 → (FUTURE, gated) production consumers
  624|         ```
  625| 
  626|         ### 2.1 MarketStateVector
  627| 
  628|         A structured, versioned interpretation object with named dimensions (see
  629|         `MSIP-1_STATE_DIMENSION_MATRIX.json`):
  630| 
  631|         - `structure_state`
  632|         - `liquidity_state`
  633|         - `volatility_state`
  634|         - `session_state`
  635|         - `trend_state`
  636|         - optional `crt_phase` (OQ-002)
  637|         - optional `setup_quality` (event-gated composite)
  638| 
  639|         Each dimension must declare:
  640| 
  641|         - candidate features / FM IDs
  642|         - output type + domain
  643|         - config ownership
  644|         - consumers
  645|         - PIT / publication semantics
  646|         - whether it depends on CRT
  647| 
  648|         ### 2.2 Config boundaries
  649| 
  650|         - New section: `msip` in production config (proposed).
  651|         - Strict load (`_require` / `from_prod_config`); no silent defaults for new knobs.
  652|         - CRT thresholds remain under `crt_engine` / `params` / `active_models` state_contracts.
  653|         - MSIP must not duplicate CRT knobs under new names.
  654| 
  655|         See `MSIP-1_CONFIG_OWNERSHIP_MATRIX.json`.
  656| 
  657|         ### 2.3 CRT relationship
  658| 
  659|         | Rule | Statement |
  660|         |---|---|
  661|         | R1 | CRT CLOSED remains authoritative for CRT transitions |
  662|         | R2 | MSIP may **read** CRT state as a dimension only if OQ-002 decides yes |
  663|         | R3 | MSIP must not implement a second state machine that redefines CRT edges |
  664|         | R4 | MSIP existence does **not** reopen CRT; CRT reopen conditions stay as in `closure_authority_index.json` |
  665|         | R5 | CH-002 emission names (`displacement_retrace`, `displacement_atr_ratio`) are CRT cache identities — MSIP must use those names for CRT-side quantities |
  666| 
  667|         Baseline extract: `MSIP-1_CRT_STATE_BASELINE.json` (9 states, transitions, state_contracts).
  668| 
  669|         ### 2.4 Feature relationship
  670| 
  671|         | Rule | Statement |
  672|         |---|---|
  673|         | F1 | Feature math remains ontology/registry/pipeline authority |
  674|         | F2 | MSIP composes features; does not re-implement FM math |
  675|         | F3 | `CANONICAL_FEATURE_CODE_SURFACE CLOSED` ≠ MSIP closed ≠ model authorization |
  676|         | F4 | Feature Query Surface is a **join tool**, not an authority that replaces lineage/closure artifacts |
  677|         | F5 | Historical fc05 dependency graph may mark structure features LEAKING; **FC1-A** is current production causal contract — freshness rules apply |
  678| 
  679|         ### 2.5 Visual validation (proposed gate, OQ-007)
  680| 
  681|         If in-scope, visual validation means:
  682| 
  683|         - overlays of MarketStateVector dimensions vs price
  684|         - encoding legends that match canonical codes (session 0/1/2, vol regime 0/1/2)
  685|         - no dashboard-only remapping without an adapter layer
  686| 
  687|         ---
  688| 
  689|         ## 3. Invariants (must hold if implemented)
  690| 
  691|         1. **No local formula math** — new quantities registered first (construction protocol).
  692|         2. **Non-transitive closure** — CRT CLOSED / feature-code CLOSED do not authorize MSIP production authority.
  693|         3. **Config-first behavioral knobs** — no magic numbers in new MSIP code paths.
  694|         4. **PIT / no lookahead** — any multi-bar dimension must be prefix-invariant.
  695|         5. **Single encoding authority per dimension** — foreign encodings require explicit adapters.
  696|         6. **Shadow-first** — production consumers off until Authority Ladder evidence.
  697|         7. **Identity preservation** — FM-021 split identity, FM-027 role grounding, M14B vol regime deps, session pipeline identity remain.
  698|         8. **Logging** — SESSION LOG + no silent truth divergence.
  699| 
  700|         ---
  701| 
  702|         ## 4. Non-goals (MSIP-1)
  703| 
  704|         - Economic edge discovery or promotion
  705|         - Retrain / re-enable Gaussian, BitNet, TradeNet, rr_fusion
  706|         - Replacing CRT as trade lifecycle authority
  707|         - Expanding the 38-dim vector without a migration program
  708|         - Resolving all M15 completion debts inside MSIP-1 (session encoding may be a **dependency**, not a free gift)
  709|         - Using backtest PnL as MSIP verification evidence
  710| 
  711|         ---
  712| 
  713|         ## 5. Gates before implementation
  714| 
  715|         | Gate | Requirement |
  716|         |---|---|
  717|         | G0 | Multi-LLM verification package complete + identical across reviewers |
  718|         | G1 | No CONTRADICTED material design claims unresolved |
  719|         | G2 | All DESIGN_DECISION_REQUIRED items either decided by user or deferred with stop boundary |
  720|         | G3 | CRT baseline parity (code VALID_TRANSITIONS ↔ YAML) holds |
  721|         | G4 | Mechanical test subset green (see test report) |
  722|         | G5 | Construction protocol classification ready for first implementation slice |
  723| 
  724|         ---
  725| 
  726|         ## 6. Stop conditions
  727| 
  728|         Stop and re-scope if:
  729| 
  730|         - verification finds MSIP requires reopening CRT CLOSED without a valid reopen condition;
  731|         - design requires ungoverned formula math;
  732|         - design assumes feature-surface or query-surface closure authorizes model use;
  733|         - consumer encoding collisions are ignored while claiming activation readiness;
  734|         - LLMs disagree on material executable facts that repository recheck cannot resolve.
  735| 
  736|         ---
  737| 
  738|         ## 7. What the repository actually does today (summary for verifiers)
  739| 
  740|         **Proven by package evidence (verifiers must re-check):**
  741| 
  742|         - Feature production: `feature_pipeline.py` (+ candle_math/derived_math) builds the 38-dim vector and structural series.
  743|         - CRT: `crt_engine_v2.py` runs 9-state SM; closed for OHLCV→TRADE_OPENED (`crt_closure_report.md`).
  744|         - Orchestration: `engine_runner.py` fuses engines; research spine may run CRT-only (F-037 class).
  745|         - `crt_feature_builder.py` is a secondary surface — package includes it so verifiers do not confuse it with pipeline authority.
  746|         - Closures are boundary-scoped (`closure_authority_index.json`).
  747| 
  748|         **Not present today:**
  749| 
  750|         - No `MarketStateVector` type or `msip` config section (as of package build).
  751|         - No MSIP interpreter module under `src/`.
  752| 
  753|         ---
  754| 
  755|         ## 8. Known friction (pre-registered)
  756| 
  757|         From M15 completion census and certification artifacts:
  758| 
  759|         - session encoding multi-surface mismatch
  760|         - trend_strength_z name collision with dual_engine
  761|         - volatility_regime int8 vs s05 strings
  762|         - FM-025 provenance unresolved (does not auto-taint FM-026)
  763|         - SUPERSEDED ema_spread/momentum_score still in 38-vector; successors unbound
  764| 
  765|         These are **not automatically MSIP blockers**, but activation claims that ignore them are invalid.
  766| 
  767|         ---
  768| 
  769|         ## 9. Success criteria for verification verdict
  770| 
  771|         | Verdict | When |
  772|         |---|---|
  773|         | **MSIP-1 VERIFIED** | Design coherent with executable reality; no material CONTRADICTED claims; open questions either decided or explicitly non-blocking; ready for construction-protocol implementation planning |
  774|         | **MSIP-1 VERIFIED WITH BLOCKERS** | Design direction sound but listed blockers must clear before implementation |
  775|         | **MSIP-1 REJECTED** | Material contradictions with repository authority/executable behavior, or design violates non-transitive closure / construction protocol |
  776| 
  777|         ---
  778| 
  779|         ## 10. Package map
  780| 
  781|         | Dir | Content |
  782|         |---|---|
  783|         | `00_manifest/` | Contract, prompt, source manifest, freshness rules |
  784|         | `01_governance/` | CLAUDE.md, assistant_project.md, closure index |
  785|         | `02_feature_authority/` | Ontology, schema, math, pipeline, FM resolve |
  786|         | `03_feature_evidence/` | Identity/deps/consumers/lineage/closure/query surface |
  787|         | `04_crt_runtime/` | CRT engine, runner, models, config, state contracts, CRT closure |
  788|         | `05_tests/` | Mechanical tests + execution report |
  789|         | `06_design/` | This contract + matrices + CRT baseline extract |
  790|         | `07_llm_responses/` | Empty; store each LLM response verbatim |
  791| 
  792|         ---
  793| 
  794|         ## 11. Explicit non-claims
  795| 
  796|         - This contract is **not** a finding in `docs/current-findings.md`.
  797|         - This contract is **not** a closure of MSIP.
  798|         - Packaging is **not** implementation.
  799|         """
  800|     )
  801|     (design_dir / "MSIP-1_DESIGN_CONTRACT.md").write_text(contract, encoding="utf-8")
  802| 
  803|     # Also copy design contract into 00_manifest as required by table
  804|     shutil.copy2(design_dir / "MSIP-1_DESIGN_CONTRACT.md", PKG / "00_manifest" / "MSIP-1_DESIGN_CONTRACT.md")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_msip1_verification_package:build_freshness_doc  scripts/governance/build_msip1_verification_package.py:933  `def build_freshness_doc() -> str:`
- scripts.governance.build_msip1_verification_package:build_verification_prompt  scripts/governance/build_msip1_verification_package.py:807  `def build_verification_prompt() -> str:`
- scripts.governance.build_msip1_verification_package:run_tests  scripts/governance/build_msip1_verification_package.py:981  `def run_tests() -> dict:`  - Run mechanical test subset; return structured report.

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

