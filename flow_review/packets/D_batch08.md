EPIC-86 TIER D batch 08 (wave D1): 8 flows, ~1429 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0325 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0325 (tier D) - root scripts.governance.seed_hypothesis_registry:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_records -> _rec
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.seed_hypothesis_registry:build_records  (scripts/governance/seed_hypothesis_registry.py:48-324)
   48| def build_records() -> list[dict]:
   49|     R: list[dict] = []
   50| 
   51|     R.append(_rec(
   52|         "H-001",
   53|         "CRT structural completion (sweep→displacement→retest) carries a standalone directional "
   54|         "edge on crypto majors under honest exits + cost.",
   55|         family="composite", status="falsified",
   56|         findings=["F-019", "F-021", "F-026"], models=["crt", "engine_runner"],
   57|         code_hypotheses=["spine", "expansion_breakout", "mean_reversion"],
   58|         notes="Program 1/2: 0 PROMOTE at M4; RETEST selection = session filter only; "
   59|               "completed funnel adds no forward asymmetry beyond sweep (underpowered).",
   60|     ))
   61|     R.append(_rec(
   62|         "H-002",
   63|         "Candle-conditional directional pockets (session × vol × momentum, h<=20) exist on "
   64|         "crypto majors.",
   65|         family="conditional", status="falsified",
   66|         findings=["F-020"], models=["crt"],
   67|         notes="Entropy 'significance' saturates at large N; 0 economic pockets.",
   68|     ))
   69|     R.append(_rec(
   70|         "H-003",
   71|         "Exit/SL-TP structure is an expectancy lever (some SL x TP cell clears E>0 with entries "
   72|         "fixed).",
   73|         family="exit", status="falsified",
   74|         findings=["F-025"], models=["rr_model"],
   75|         notes="42-cell grid: every E_oos<0; bottleneck is entry information (reality_gap +4.16R).",
   76|     ))
   77|     R.append(_rec(
   78|         "H-004",
   79|         "Coarser timeframes (H1/H4) rescue the directional edge that is null at M15.",
   80|         family="htf", status="falsified",
   81|         findings=["F-027"], models=["crt"],
   82|         notes="Program 3A: 0 PROMOTE at H1/H4; H4 expansion_breakout only reaches cost-recovery.",
   83|     ))
   84|     R.append(_rec(
   85|         "H-005",
   86|         "A P&F (PNF-v1) double-top/bottom interpreter carries a standalone edge on crypto majors.",
   87|         family="interpreter", status="frozen",
   88|         findings=["F-028"],
   89|         notes="Shadow-measured REJECT, worse than random controls; reopen only via a NEW ontology.",
   90|     ))
   91|     R.append(_rec(
   92|         "H-006",
   93|         "Contemporaneous volatility-regime LEVEL conditioning is economically consumable in the "
   94|         "spot directional architecture.",
   95|         family="regime", status="falsified",
   96|         findings=["F-030"],
   97|         programs=["docs/research-readiness/program-4-nondirectional-preregistration.md"],
   98|         notes="Vol memory real (H_atr 0.885) but 0 exploitable cells; L1 information, not L2 value.",
   99|     ))
  100|     R.append(_rec(
  101|         "H-007",
  102|         "A forward Markov P^H regime-transition forecast adds exploitable information beyond the "
  103|         "current vol level and persistence.",
  104|         family="regime", status="falsified",
  105|         findings=["F-043"],
  106|         programs=["docs/research-readiness/program-4b-transition-preregistration.md"],
  107|         notes="All 10 toy consumer x scope combos REGIME_REDUNDANT (within-tercile-shuffle control).",
  108|     ))
  109|     R.append(_rec(
  110|         "H-008",
  111|         "The MTF compression→expansion TRANSITION channel is directionally consumable "
  112|         "(compression_breakout clears the M4 gate).",
  113|         family="transition", status="falsified",
  114|         findings=["F-040"], code_hypotheses=["compression_breakout"],
  115|         programs=["docs/research/preregistration-program-4bcd.md"],
  116|         notes="Stage-1 informative (p~0.0005, universal, persistent); Stage-2 economic 0 PROMOTE — "
  117|               "binding constraint is the execution model, not predictability.",
  118|     ))
  119|     R.append(_rec(
  120|         "H-009",
  121|         "Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is "
  122|         "monetizable net of costs.",
  123|         family="cross_sectional", status="falsified",
  124|         findings=["F-032"],
  125|         programs=["docs/research-readiness/program-5-cross-sectional-preregistration.md"],
  126|         notes="0 PROMOTE, all 5 interpreters REJECT; lone positive cell is a long-leg/beta artifact.",
  127|     ))
  128|     R.append(_rec(
  129|         "H-010",
  130|         "Carry/basis is an informative SIGNAL for cross-sectional spot dispersion on crypto majors.",
  131|         family="carry", status="falsified",
  132|         findings=["F-033"],
  133|         programs=["docs/research-readiness/program-6-carry-basis-preregistration.md"],
  134|         notes="All 8 interpreters REJECT, below Authority-Level-1; scope = signal-on-dispersion only.",
  135|     ))
  136|     R.append(_rec(
  137|         "H-011",
  138|         "Carry HARVEST (hold perp to earn funding +/- basis convergence) clears costs on crypto "
  139|         "majors.",
  140|         family="carry", status="falsified",
  141|         findings=["F-034"],
  142|         programs=["docs/research-readiness/program-6b-carry-harvest-preregistration.md"],
  143|         notes="Funding income real (+1..+6 bps/rebalance) but < ~24 bps turnover; all twins "
  144|               "DIAGNOSTIC_NEGATIVE. Low-turnover cash-and-carry = separate untested construction.",
  145|     ))
  146|     R.append(_rec(
  147|         "H-012",
  148|         "The crypto entry-information null (F-019…F-028) GENERALIZES to FX majors under the "
  149|         "verbatim M4 gate.",
  150|         family="cross_asset", status="validated",
  151|         findings=["F-035"], models=["crt"],
  152|         notes="0 PROMOTE on 5 FX majors; toys well-powered decisively negative; PF<<1 keeps the "
  153|               "direction null robust to the 12bps cost caveat.",
  154|     ))
  155|     R.append(_rec(
  156|         "H-013",
  157|         "The weekly liquidity-sweep ontology (ICT/CRT Mon+Tue accumulation → Wed-Fri sweep → "
  158|         "reversal) clears the M4 gate on FX majors.",
  159|         family="structural", status="falsified",
  160|         findings=["F-042"], models=["crt"],
  161|         code_hypotheses=["weekly_sweep_reversal"],
  162|         notes="Program 8: 0 PROMOTE across 6 scopes; beats controls but absolute expectancy "
  163|               "negative. Pre-reg: docs/research-readiness/program-8-weekly-crt-sweep-"
  164|               "preregistration.md (untracked at seed time — cited here, not path-checked).",
  165|     ))
  166|     R.append(_rec(
  167|         "H-014",
  168|         "The feature-pipeline center=True swing lookahead and volatility_regime global-rank are "
  169|         "FATAL training contamination that invalidates the model corpus.",
  170|         family="pipeline", status="falsified",
  171|         findings=["F-029"], models=["ema_momentum_kernel", "feature_cluster_similarity"],
  172|         notes="Byte-identical A/B across crypto majors — the leakage path does not exist for "
  173|               "trade generation; the adversarial verdict was DOC_DRIFT.",
  174|     ))
  175|     R.append(_rec(
  176|         "H-015",
  177|         "ZoneGate feature-space neighborhood quality is a pivotal selection lever in gate-ON "
  178|         "fusion.",
  179|         family="zone", status="falsified",
  180|         findings=["F-036", "F-041"], models=["feature_cluster_similarity"],
  181|         notes="dG001 == 0 across weight x threshold; zone non-pivotal (redundant/decision-"
  182|               "dominated, not weak). Label quality question stays open under F-041 Phase-5 gate.",
  183|     ))
  184|     R.append(_rec(
  185|         "H-016",
  186|         "An M5-base multi-TF expansion with a non-directional OCO straddle consumer (Program 9: "
  187|         "9a/9b/9c) carries incremental information beyond M15 and clears Gate A+B.",
  188|         family="transition", status="open",
  189|         code_hypotheses=["compression_box_straddle"],
  190|         programs=["docs/research/preregistration-program-9.md"],
  191|         notes="Pre-registered before any run; reopens Program 4 via both legal keys (new M5 "
  192|               "corpus + new non-directional ontology). No findings yet.",
  193|     ))
  194|     R.append(_rec(
  195|         "H-017",
  196|         "During CRT active-candidate occupancy (SWEEP/DISPLACEMENT/EXPANSION/RETEST/EXECUTION), "
  197|         "shadow MarketStateVector partitions identify independent market-state conditions "
  198|         "associated with materially different forward price distributions not represented by "
  199|         "the active CRT candidate (Phase-1 XAUUSD M15).",
  200|         family="msip_shadow", status="validated",
  201|         findings=[], models=["crt"],
  202|         code_hypotheses=[],
  203|         programs=[
  204|             "docs/research-readiness/h-msip-001-continuous-market-state-preregistration.md",
  205|             "docs/research-readiness/h-msip-001-experiment-definition.json",
  206|             "docs/research-readiness/h-msip-001-run-findings.md",
  207|         ],
  208|         evidence=[
  209|             {
  210|                 "type": "doc",
  211|                 "path": "docs/governance/msip_shadow_design_v1/MSIP_DECISION_C_FROZEN_POSTURE_V1.md",
  212|             },
  213|             {
  214|                 "type": "doc",
  215|                 "path": "docs/governance/msip_shadow_implementation_plan_v1/G_IMPL_01_EVIDENCE_PACKAGE_V1.md",
  216|             },
  217|             {
  218|                 "type": "doc",
  219|                 "path": "docs/governance/crt_local_math_authority_resolution_v1/"
  220|                         "CRT_LOCAL_MATH_AUTHORITY_RESOLUTION_V1.md",
  221|             },
  222|             {
  223|                 "type": "doc",
  224|                 "path": "docs/research-readiness/h-msip-001-run-findings.md",
  225|             },
  226|             {
  227|                 "type": "doc",
  228|                 "path": "results/research/h_msip_001/H_017_EXPERIMENT_EVIDENCE_V1.json",
  229|             },
  230|         ],
  231|         notes="Alias H-MSIP-001. PRESERVED under ORIGINAL_±32_BAR_MATCHED_ESTIMAND_ONLY "
  232|               "(P-BOS=+1 micro residual). GENERALIZATION NOT_SUPPORTED (H-018). "
  233|               "THREAD SCOPE_CLOSED. Occupancy-wide P-BOS=+1 NOT_SUPPORTED. No economic/"
  234|               "trading/MSIP/CRT/threshold/migration/production authority. "
  235|               "See h-msip-001-h018-thread-closure.md.",
  236|     ))
  237|     R.append(_rec(
  238|         "H-018",
  239|         "The H-017 P-BOS=+1 residual on R_8 remains directionally and statistically stable "
  240|         "under alternative pre-registered control constructions (overlap-weighted broader "
  241|         "treatment; time-blocked stratification) that reduce dependence on ±32-bar exact "
  242|         "matching (Phase-1 XAUUSD M15).",
  243|         family="msip_shadow", status="falsified",
  244|         findings=[], models=["crt"],
  245|         code_hypotheses=[],
  246|         programs=[
  247|             "docs/research-readiness/h-msip-002-match-attrition-preregistration.md",
  248|             "docs/research-readiness/h-msip-002-experiment-definition.json",
  249|             "docs/research-readiness/h-msip-002-run-findings.md",
  250|             "docs/research-readiness/h-msip-001-h018-thread-closure.md",
  251|         ],
  252|         evidence=[
  253|             {
  254|                 "type": "doc",
  255|                 "path": "docs/research-readiness/h-msip-001-run-findings.md",
  256|             },
  257|             {
  258|                 "type": "doc",
  259|                 "path": "results/research/h_msip_001/H_017_OWNER_ACCEPTANCE_V1.json",
  260|             },
  261|             {
  262|                 "type": "doc",
  263|                 "path": "results/research/h_msip_002/H_018_EXPERIMENT_EVIDENCE_V1.json",
  264|             },
  265|             {
  266|                 "type": "doc",
  267|                 "path": "results/research/h_msip_002/H_018_OWNER_ACCEPTANCE_V1.json",
  268|             },
  269|             {
  270|                 "type": "doc",
  271|                 "path": "docs/research-readiness/h-msip-002-run-findings.md",
  272|             },
  273|         ],
  274|         notes="Alias H-MSIP-002. Owner-accepted MATCHING_DEPENDENT. E0 rep H-017; E1/E2 "
  275|               "sign reverse with adequate E1 overlap. Closes H-017/H-018 thread "
  276|               "(H-017 preserved matched-scope only). No rescue of P-BOS=+1. RESEARCH_ONLY.",
  277|     ))
  278|     R.append(_rec(
  279|         "H-019",
  280|         "On XAUUSD M15, a trailing big-mother filter raises the next-block inside-close "
  281|         "rate versus the unfiltered mother/test pair rate (structure only; no y).",
  282|         family="mother_range", status="validated",
  283|         findings=[], models=[],
  284|         created="2026-08-23T00:00:00Z",
  285|         programs=[
  286|             "scripts/analysis/mother_range_inside_close.py",
  287|             "docs/analysis/mother-range-structure-2026-08-23.md",
  288|             "docs/research/mother_range_trade_object.md",
  289|         ],
  290|         evidence=[
  291|             {"type": "doc", "path": "docs/analysis/mother-range-structure-2026-08-23.md"},
  292|             {"type": "code", "path": "scripts/analysis/mother_range_inside_close.py"},
  293|             {"type": "doc", "path": "docs/research/mother_range_trade_object.md"},
  294|         ],
  295|         notes="SEM-026 structural primitive. Calendar x=16: 3094 pairs, inside-close 51.7% "
  296|               "(1600/3094); P90/100 big-mother 70.6% (n=378); 1.5xATR/20 66.9% (n=478, "
  297|               "320 big+inside). PROMOTION NOT ELIGIBLE. Missing: cross-instrument structure "
  298|               "census. Not an economic claim. Distinct from identity L5 4-of-4 and from F-086.",
  299|     ))
  300|     R.append(_rec(
  301|         "H-020",
  302|         "A t=0 fade after a big inside-close (SEM-026, MC-MRANGE-XAUUSD-M15-V1) has "
  303|         "holdout expectancy that generalizes (train and holdout same sign; economic_claims_allowed).",
  304|         family="mother_range", status="frozen",
  305|         findings=["F-090"], models=[],
  306|         created="2026-08-23T00:00:00Z",
  307|         programs=[
  308|             "docs/research/mother_range_trade_object.md",
  309|             "configs/research/measurement_contracts/instances/MC-MRANGE-XAUUSD-M15-V1.json",
  310|             "docs/analysis/mother-range-holdout-2026-08-23.md",
  311|         ],
  312|         evidence=[
  313|             {"type": "finding", "path": "docs/current-findings.md"},
  314|             {"type": "doc", "path": "docs/analysis/mother-range-holdout-2026-08-23.md"},
  315|             {"type": "doc", "path": "docs/research-readiness/mother_range_mc_mrange_xauusd_m15_v1_metrics.json"},
  316|             {"type": "code", "path": "src/research/mother_range/geometry.py"},
  317|             {"type": "test", "path": "tests/research/test_mother_range_trade_object.py"},
  318|         ],
  319|         notes="Holdout n=59 net +0.204R diagnostic-pass; train n=240 net -0.252R (sign flip). "
  320|               "FROZEN pending a NEW MC-* or a cross-instrument test. PROMOTION NOT ELIGIBLE. "
  321|               "economic_claims_allowed false. Does not reopen F-086. Does not rewrite identity L5. "
  322|               "Does not merge H-019 into production.",
  323|     ))
  324|     return R

### scripts.governance.seed_hypothesis_registry:_rec  (scripts/governance/seed_hypothesis_registry.py:31-45)
   31| def _rec(
   32|     hid: str, statement: str, *, family: str | None = None, status: str,
   33|     findings: list[str] | None = None, models: list[str] | None = None,
   34|     code_hypotheses: list[str] | None = None, programs: list[str] | None = None,
   35|     evidence: list[dict] | None = None, notes: str = "",
   36|     created: str = _TS, last_validated: str | None = None,
   37| ) -> dict:
   38|     return {
   39|         "id": hid, "statement": statement, "family": family, "status": status,
   40|         "authority": "research",
   41|         "findings": findings or [], "models": models or [],
   42|         "code_hypotheses": code_hypotheses or [], "programs": programs or [],
   43|         "evidence": evidence or [],
   44|         "created": created, "last_validated": last_validated or created, "notes": notes,
   45|     }
TRIVIAL (omitted, <= 4 lines): main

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


============================== PACKET D-0326 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0326 (tier D) - root scripts.governance.seed_script_registry:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.seed_script_registry:main  (scripts/governance/seed_script_registry.py:1091-1113)
 1091| def main(argv: list[str] | None = None) -> int:
 1092|     ap = argparse.ArgumentParser(description="Seed data/script_registry.jsonl (SITS)")
 1093|     ap.add_argument("--stubs", default=str(DEFAULT_STUBS), help="PRIMARY stubs JSONL path")
 1094|     ap.add_argument("--out", default=str(OUT), help="Generated registry JSONL path")
 1095|     ap.add_argument(
 1096|         "--no-control-plane-link",
 1097|         action="store_true",
 1098|         help="Skip CommandSpec reverse-map (debug / unit isolation)",
 1099|     )
 1100|     args = ap.parse_args(argv)
 1101| 
 1102|     if args.no_control_plane_link:
 1103|         stubs = read_jsonl(Path(args.stubs)) if Path(args.stubs).exists() else []
 1104|         records = apply_overlays(stubs, OVERLAYS)
 1105|     else:
 1106|         records = build_records(
 1107|             Path(args.stubs),
 1108|             OVERLAYS,
 1109|             link_control_plane=True,
 1110|         )
 1111|     n = ScriptRegistry.dump(args.out, records)
 1112|     print(f"Seeded {n} script records -> {args.out}")
 1113|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
- governance.script_seed:apply_overlays  src/governance/script_seed.py:22  `def apply_overlays(stubs: list[dict], overlays: list[dict]) -> list[dict]:`  - Match overlays by path or id; overlay fields win (except id).
- governance.script_seed:build_records  src/governance/script_seed.py:101  `def build_records(`  - Load stubs → overlays → optional CommandSpec reverse-map.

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


============================== PACKET D-0327 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0327 (tier D) - root scripts.governance.seed_semantic_os:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_records -> _stamp -> _write_meta
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.seed_semantic_os:main  (scripts/governance/seed_semantic_os.py:98-145)
   98| def main(argv: list[str] | None = None) -> int:
   99|     parser = argparse.ArgumentParser(description="Seed the Semantic OS JSONL projection.")
  100|     parser.add_argument("--source", default=str(_SOURCE_DIR), help="hand-authored YAML directory")
  101|     parser.add_argument("--out", default=str(_OUT_DIR), help="output directory for the projection")
  102|     parser.add_argument("--objects", action="store_true", help="also build the generated Object layer")
  103|     parser.add_argument("--universe", default="code", choices=("code", "all"),
  104|                         help="object universe: 'code' = src+scripts+root, 'all' adds tests")
  105|     parser.add_argument("--check", action="store_true", help="validate only; write nothing")
  106|     args = parser.parse_args(argv)
  107| 
  108|     source = Path(args.source)
  109|     out_dir = Path(args.out)
  110| 
  111|     reg = SemanticOSRegistry.load(source)
  112|     errors = reg.validate_all()
  113|     if errors:
  114|         print(f"SEMANTIC OS: INVALID — {len(errors)} error(s)")
  115|         for err in errors:
  116|             print(f"  {err}")
  117|         return 1
  118| 
  119|     records = build_records(source)
  120|     counts = {key: len(values) for key, values in records.items()}
  121| 
  122|     if args.check:
  123|         print(f"SEMANTIC OS: VALID — {counts}")
  124|         return 0
  125| 
  126|     for key, values in records.items():
  127|         SemanticOSRegistry.dump(out_dir / f"{key}.jsonl", values)
  128| 
  129|     extra: dict = {}
  130|     if args.objects:
  131|         from governance.semantic_objects import build_objects, coverage_report  # lazy: Phase 2
  132| 
  133|         objects = build_objects(universe=args.universe, generated_at=_TS)
  134|         path = out_dir / "objects.jsonl"
  135|         path.parent.mkdir(parents=True, exist_ok=True)
  136|         with path.open("w", encoding="utf-8", newline="\n") as fh:
  137|             for obj in objects:
  138|                 fh.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n")
  139|         counts["objects"] = len(objects)
  140|         extra["object_universe"] = args.universe
  141|         extra["coverage_gaps"] = coverage_report(objects)
  142| 
  143|     _write_meta(out_dir, counts, extra)
  144|     print(f"SEMANTIC OS: seeded {counts} -> {out_dir.relative_to(_ROOT).as_posix()}")
  145|     return 0

### scripts.governance.seed_semantic_os:build_records  (scripts/governance/seed_semantic_os.py:55-76)
   55| def build_records(directory: Path = _SOURCE_DIR) -> dict[str, list[dict]]:
   56|     reg = SemanticOSRegistry.load(directory)
   57| 
   58|     # file_identities = curated (Tier 1/2, hand-authored) ∪ Tier-3 (machine-derived path slugs
   59|     # for every remaining code-universe path). Tier 3 is never materialized in the YAML — see
   60|     # src/governance/semantic_identity.py's module docstring for why.
   61|     from governance.semantic_identity import derive_tier3_identities
   62|     from governance.semantic_objects import discover_universe
   63| 
   64|     curated_identities = reg.file_identities
   65|     derived_identities = derive_tier3_identities(discover_universe("code"), curated_identities)
   66|     identities = sorted(
   67|         [*curated_identities.values(), *derived_identities], key=lambda r: r["id"]
   68|     )
   69| 
   70|     return {
   71|         "concepts": [_stamp(r) for r in sorted(reg.concepts.values(), key=lambda r: r["id"])],
   72|         "boundaries": [_stamp(r) for r in sorted(reg.boundaries.values(), key=lambda r: r["id"])],
   73|         "journeys": [_stamp(r) for r in sorted(reg.journeys.values(), key=lambda r: r["id"])],
   74|         "contracts": [_stamp(r) for r in sorted(reg.contracts.values(), key=lambda r: r["id"])],
   75|         "file_identities": [_stamp(r) for r in identities],
   76|     }

### scripts.governance.seed_semantic_os:_stamp  (scripts/governance/seed_semantic_os.py:45-52)
   45| def _stamp(record: dict) -> dict:
   46|     """Attach the computed (C) fields the YAML deliberately does not carry."""
   47|     out = dict(record)
   48|     out["created"] = _TS
   49|     out["last_validated"] = _TS
   50|     out["schema_version"] = SCHEMA_VERSION
   51|     out["authority"] = AUTHORITY  # pinned literal — §6.5, never inherited from the YAML
   52|     return out

### scripts.governance.seed_semantic_os:_write_meta  (scripts/governance/seed_semantic_os.py:79-95)
   79| def _write_meta(out_dir: Path, counts: dict[str, int], extra: dict | None = None) -> None:
   80|     meta = {
   81|         "_doc": "GENERATED by scripts/governance/seed_semantic_os.py — do not hand-edit.",
   82|         "schema_version": SCHEMA_VERSION,
   83|         "authority": AUTHORITY,
   84|         "generated_at_utc": _TS,
   85|         "source_dir": "docs/governance/semantic_os",
   86|         "counts": counts,
   87|     }
   88|     if extra:
   89|         meta.update(extra)
   90|     out_dir.mkdir(parents=True, exist_ok=True)
   91|     (out_dir / "index_meta.json").write_text(
   92|         json.dumps(meta, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
   93|         encoding="utf-8",
   94|         newline="\n",
   95|     )
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_objects:build_objects  src/governance/semantic_objects.py:485  `def build_objects(`  - Compute the full Object layer. Deterministic: sorted paths, sorted values, no clock reads.
- governance.semantic_objects:coverage_report  src/governance/semantic_objects.py:657  `def coverage_report(objects: list[dict]) -> dict:`  - Publish every denominator gap rather than adopting an artifact's stale row count.
- governance.semantic_identity:derive_tier3_identities  src/governance/semantic_identity.py:119  `def derive_tier3_identities(paths: Iterable[str], curated: dict[str, dict]) -> list[dict]:`  - Machine-derived identities for every path in ``paths`` not already claimed by ``curated``.
- governance.semantic_objects:discover_universe  src/governance/semantic_objects.py:154  `def discover_universe(universe: str = "code", root: Path = _ROOT) -> list[str]:`  - Every Python file in scope, from DISK — the denominator, never an artifact's row count.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate_all[5]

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


============================== PACKET D-0328 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0328 (tier D) - root scripts.governance.semantic_os_integration:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256 -> _git
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.semantic_os_integration:main  (scripts/governance/semantic_os_integration.py:39-86)
   39| def main(argv=None) -> int:
   40|     from semantics.integration.observe import (
   41|         MONTH_SLICE, observe_backtest, plain_backtest, prod_version, read_events, replay_gate,
   42|     )
   43| 
   44|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   45|     ap.add_argument("--csv", default=str(MONTH_SLICE), help="XAUUSD M15 corpus (default: the one-month slice)")
   46|     ap.add_argument("--instrument", default="XAUUSD")
   47|     ap.add_argument("--out", default=str(ROOT / "results" / "semantic_os_integration"))
   48|     ap.add_argument("--version", default=None,
   49|                     help="run under this config version (e.g. a non-promoted shadow) instead of ACTIVE_VERSION")
   50|     args = ap.parse_args(argv)
   51| 
   52|     from semantics.integration import CheckContext, d_levels, run_checks, write_report
   53|     from semantics.registry import active_config_value, load_concept_contracts, load_representation_shards
   54| 
   55|     csv = Path(args.csv).resolve()
   56|     out = Path(args.out) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   57|     with prod_version(args.version):
   58|         from config_layer.production_config import get_prod_section
   59| 
   60|         sweep_semantics = get_prod_section("feature_pipeline")["sweep_semantics"]
   61|         observed = observe_backtest(csv, out, instrument=args.instrument)
   62|         plain = plain_backtest(csv, out, instrument=args.instrument)
   63|     gate = replay_gate(observed.events, read_events(plain))
   64|     manifest = json.loads((observed.run_dir / "run_manifest.json").read_text(encoding="utf-8"))
   65|     identity = {
   66|         "corpus": str(csv), "corpus_sha256": _sha256(csv), "bars_observed": len(observed.bars),
   67|         "bars_with_feature_row": len(observed.features or {}),
   68|         "config_version": manifest.get("fingerprint", {}).get("config_version"),
   69|         "config_hash": manifest.get("fingerprint", {}).get("config_hash"),
   70|         "code_sha": _git("rev-parse", "HEAD"), "tree_dirty": bool(_git("status", "--porcelain", "--", "src")),
   71|         "observed_run": str(observed.run_dir), "plain_run": str(plain),
   72|         "entry_semantics": active_config_value("setup.entry_semantics"),
   73|         "version_override": args.version, "sweep_semantics": sweep_semantics,
   74|     }
   75|     concepts = load_concept_contracts()["concepts"]
   76|     shards = load_representation_shards()
   77|     if gate["status"] != "PASS":
   78|         summary = write_report(out, [], identity, gate, d_levels(concepts, shards, []))
   79|         print(json.dumps({"out": str(out), **summary["replay_gate"]}, indent=2))
   80|         return 2
   81|     rows = run_checks(CheckContext(observed.bars, observed.events, concepts,
   82|                                    features=observed.features, history=observed.history), shards)
   83|     summary = write_report(out, rows, identity, gate, d_levels(concepts, shards, rows))
   84|     print(json.dumps({"out": str(out), "replay_gate": gate["status"], "verdicts": summary["verdicts"],
   85|                       "d_levels": summary["d_levels"]}, indent=2))
   86|     return 0

### scripts.governance.semantic_os_integration:_sha256  (scripts/governance/semantic_os_integration.py:27-32)
   27| def _sha256(path: Path) -> str:
   28|     h = hashlib.sha256()
   29|     with path.open("rb") as fh:
   30|         for chunk in iter(lambda: fh.read(1 << 20), b""):
   31|             h.update(chunk)
   32|     return h.hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.observe:prod_version  src/semantics/integration/observe.py:148  `def prod_version(version: Optional[str]):`  - Run under a non-active config version (e.g. a shadow), the way crt_overlay /
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- semantics.integration.observe:observe_backtest  src/semantics/integration/observe.py:205  `def observe_backtest(csv: Path, output: Path, *, instrument: str = "XAUUSD") -> Observation:`
- semantics.integration.observe:plain_backtest  src/semantics/integration/observe.py:219  `def plain_backtest(csv: Path, output: Path, *, instrument: str = "XAUUSD") -> Path:`
- semantics.integration.observe:replay_gate  src/semantics/integration/observe.py:227  `def replay_gate(observed_events: list, plain_events: list) -> dict:`  - PASS iff the observed run emitted exactly the plain run's event stream (on _GATE_FIELDS).
- semantics.integration.observe:read_events  src/semantics/integration/observe.py:200  `def read_events(run_dir: Path) -> list:`
- semantics.registry:active_config_value  src/semantics/registry.py:160  `def active_config_value(ref: str) -> Any:`  - Value of a dotted `section.key` reference in the ACTIVE_VERSION production config.
- semantics.registry:load_concept_contracts  src/semantics/registry.py:96  `def load_concept_contracts(path: Optional[Path] = None) -> dict:`
- semantics.registry:load_representation_shards  src/semantics/registry.py:100  `def load_representation_shards(directory: Optional[Path] = None) -> dict[str, dict]:`
- semantics.integration.report:write_report  src/semantics/integration/report.py:75  `def write_report(out: Path, rows: list[Row], identity: dict, gate: dict, levels: list[dict]) -> dict:`
- semantics.integration.report:d_levels  src/semantics/integration/report.py:23  `def d_levels(concepts: dict, shards: dict, rows: Iterable[Row]) -> list[dict]:`
- semantics.integration.checks:run_checks  src/semantics/integration/checks.py:786  `def run_checks(ctx: CheckContext, shards: dict) -> list[Row]:`
TRIVIAL (omitted, <= 4 lines): _git

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], semantics.integration.CheckContext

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


============================== PACKET D-0329 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0329 (tier D) - root scripts.governance.semantic_os_trade_window:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.semantic_os_trade_window:main  (scripts/governance/semantic_os_trade_window.py:34-119)
   34| def main(argv=None) -> int:
   35|     from semantics.integration import select_window as sw
   36|     from semantics.integration.observe import plain_backtest, read_events
   37|     from semantics.registry import active_config_value
   38| 
   39|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   40|     ap.add_argument("--corpus", default=str(ROOT / "data" / "mt5" / "XAUUSD_M15.csv"))
   41|     ap.add_argument("--full-run", default="", help="existing plain full-corpus run dir (else one is run)")
   42|     ap.add_argument("--out", default=str(ROOT / "results" / "semantic_os_integration" / "r1c_scan"))
   43|     ap.add_argument("--slice-dir", default=str(ROOT / "data" / "mt5"))
   44|     ap.add_argument("--max-attempts", type=int, default=4)
   45|     args = ap.parse_args(argv)
   46| 
   47|     corpus, out = Path(args.corpus).resolve(), Path(args.out)
   48|     full = Path(args.full_run) if args.full_run else plain_backtest(corpus, out / "full")
   49|     trades = sw.read_trades(next(full.glob("*_trades.csv")))
   50|     stamps = sw.read_timestamps(corpus)
   51|     sweeps = sw.founding_sweeps(read_events(full))
   52|     warmup = int(active_config_value("backtest.warmup_candles"))
   53|     htf = int(active_config_value("backtest.htf_candles_per_range"))
   54| 
   55|     attempts = []
   56|     window = None
   57|     for attempt in range(args.max_attempts):
   58|         lead = warmup + htf * (2 ** (attempt + 1))
   59|         grid = htf if str(active_config_value("backtest.htf_clock_basis")) == "count" else 1
   60|         window = sw.choose_window(trades, stamps, sweeps, lead, grid=grid)
   61|         if window is None:
   62|             break
   63|         expected = sw.window_trades(trades, window)
   64|         slice_path = sw.write_slice(corpus, window.start_row, window.end_row, Path(args.slice_dir))
   65|         try:
   66|             slice_run = plain_backtest(slice_path, out / f"verify_{attempt}")
   67|         except SystemExit as exc:
   68|             # The backtest's own preflight refused the slice (e.g. clock provenance UNREVIEWED,
   69|             # F-066). Record it and stop: no retry can fix a gate that needs a human declaration.
   70|             attempts.append({"lead_bars": lead, "slice": str(slice_path), "bars": window.bars,
   71|                              "expected_trades": [t.key() for t in expected], "reproduced": False,
   72|                              "slice_rejected": f"backtest preflight exited {exc.code}; see the backtest log "
   73|                                                "(clock provenance needs: scripts/governance/review_ohlcv_clocks.py --review)"})
   74|             break
   75|         got = sw.read_trades(next(slice_run.glob("*_trades.csv"))) if list(slice_run.glob("*_trades.csv")) else []
   76|         same = [t.key() for t in got] == [t.key() for t in expected]
   77|         attempts.append({"lead_bars": lead, "grid": grid, "start_row": window.start_row,
   78|                          "slice": str(slice_path), "bars": window.bars,
   79|                          "slice_run": str(slice_run), "expected_trades": [t.key() for t in expected],
   80|                          "slice_trades": [t.key() for t in got], "reproduced": same,
   81|                          "slice_satisfied": sw.satisfied(got)})
   82|         if same:
   83|             break
   84| 
   85|     manifest = json.loads((full / "run_manifest.json").read_text(encoding="utf-8"))
   86|     result = {
   87|         "experiment": "R1-C trade-exercising corpus selection (SEMANTIC_OS_V2_MEANING_PLANE.md §16)",
   88|         "provenance": "engine output only (trades CSV + events.jsonl of a plain backtest); "
   89|                       "no Semantic OS verdict, UNEXPLAINED row or contract disagreement was read",
   90|         "source_corpus": {"path": str(corpus), "sha256": _sha256(corpus), "rows": len(stamps)},
   91|         "config": {"active_version": manifest.get("fingerprint", {}).get("config_version"),
   92|                    "config_hash": manifest.get("fingerprint", {}).get("config_hash"),
   93|                    "entry_semantics": active_config_value("setup.entry_semantics")},
   94|         "code_sha": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
   95|         "full_run": str(full),
   96|         "full_corpus_trades": len(trades),
   97|         "full_corpus_satisfies": sw.satisfied(trades),
   98|         "algorithm": {"module": "src/semantics/integration/select_window.py",
   99|                       "doc": inspect.getdoc(sw), "hard": list(sw.HARD), "preference": list(sw.PREFERENCE)},
  100|         "attempts": attempts,
  101|     }
  102|     if window is not None and attempts:
  103|         chosen = attempts[-1]
  104|         result["selected"] = {
  105|             "slice": chosen["slice"], "slice_sha256": _sha256(Path(chosen["slice"])),
  106|             "start": stamps[window.start_row].isoformat(), "end": stamps[window.end_row].isoformat(),
  107|             "start_row": window.start_row, "end_row": window.end_row, "bars": window.bars,
  108|             "trades": [t.__dict__ | {"opened_at": t.opened_at.isoformat(), "closed_at": t.closed_at.isoformat(),
  109|                                      "lifecycle": sorted(t.lifecycle)} for t in sw.window_trades(trades, window)],
  110|             "criteria_satisfied": window.satisfied,
  111|             "criteria_unavailable": sw.unavailable(trades, window),
  112|             "reproduced_on_slice": chosen["reproduced"],
  113|             "slice_rejected": chosen.get("slice_rejected"),
  114|         }
  115|     out.mkdir(parents=True, exist_ok=True)
  116|     (out / "selection.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
  117|     print(json.dumps({k: result.get(k) for k in ("full_corpus_trades", "full_corpus_satisfies", "selected")},
  118|                      indent=2, default=str))
  119|     return 0 if result.get("selected", {}).get("reproduced_on_slice") else 2

### scripts.governance.semantic_os_trade_window:_sha256  (scripts/governance/semantic_os_trade_window.py:26-31)
   26| def _sha256(path: Path) -> str:
   27|     h = hashlib.sha256()
   28|     with path.open("rb") as fh:
   29|         for chunk in iter(lambda: fh.read(1 << 20), b""):
   30|             h.update(chunk)
   31|     return h.hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.observe:plain_backtest  src/semantics/integration/observe.py:219  `def plain_backtest(csv: Path, output: Path, *, instrument: str = "XAUUSD") -> Path:`
- semantics.integration.select_window:read_trades  src/semantics/integration/select_window.py:72  `def read_trades(path: Path) -> list[EngineTrade]:`
- semantics.integration.select_window:read_timestamps  src/semantics/integration/select_window.py:84  `def read_timestamps(corpus: Path) -> list[datetime]:`
- semantics.integration.select_window:founding_sweeps  src/semantics/integration/select_window.py:91  `def founding_sweeps(events: Sequence[dict]) -> list[datetime]:`
- semantics.integration.observe:read_events  src/semantics/integration/observe.py:200  `def read_events(run_dir: Path) -> list:`
- semantics.registry:active_config_value  src/semantics/registry.py:160  `def active_config_value(ref: str) -> Any:`  - Value of a dotted `section.key` reference in the ACTIVE_VERSION production config.
- semantics.integration.select_window:choose_window  src/semantics/integration/select_window.py:114  `def choose_window(trades: Sequence[EngineTrade], stamps: Sequence[datetime], sweeps: Sequence[datetime],`
- semantics.integration.select_window:window_trades  src/semantics/integration/select_window.py:164  `def window_trades(trades: Sequence[EngineTrade], window: Window) -> list[EngineTrade]:`
- semantics.integration.select_window:write_slice  src/semantics/integration/select_window.py:141  `def write_slice(corpus: Path, start_row: int, end_row: int, out_dir: Path) -> Path:`  - Copy rows [start_row, end_row] verbatim (header kept). Name XAUUSD_W<start>-to-<end>.csv.
- semantics.integration.select_window:satisfied  src/semantics/integration/select_window.py:106  `def satisfied(trades: Sequence[EngineTrade]) -> list[str]:`
- semantics.integration.select_window:unavailable  src/semantics/integration/select_window.py:133  `def unavailable(trades: Sequence[EngineTrade], window: Window) -> list[str]:`  - Criteria the chosen window lacks, split by whether ANY run of the corpus could have them.
- semantics.integration.select_window:EngineTrade.key  src/semantics/integration/select_window.py:55  `def key(self) -> tuple:`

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


============================== PACKET D-0330 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0330 (tier D) - root scripts.governance.three_authority_surplus_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): render_md
- Called from: scripts.governance.three_authority_surplus_census:write_artifacts

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.three_authority_surplus_census:render_md  (scripts/governance/three_authority_surplus_census.py:731-859)
  731| def render_md(doc: dict[str, Any]) -> str:
  732|     s = doc["summary"]
  733|     lines = [
  734|         f"# Three-Authority Declaration Surplus Census ({doc['date']})",
  735|         "",
  736|         f"| Field | Value |",
  737|         f"|---|---|",
  738|         f"| Schema | `{doc['schema']}` |",
  739|         f"| Status | **{doc['status']}** — observational only |",
  740|         f"| ACTIVE_VERSION | `{doc['active_version']}` |",
  741|         f"| Authority | {doc['authority']} |",
  742|         f"| Machine ledger | [`{JSON_PATH.name}`]({JSON_PATH.name}) |",
  743|         "",
  744|         "## Authority model (frozen)",
  745|         "",
  746|         "| Layer | Home | Owns | Must not own |",
  747|         "|---|---|---|---|",
  748|         "| **WHAT** | `configs/formulas/market_ontology.yaml` | FM identity, formulas, impl bindings | thresholds, state graph |",
  749|         "| **WHO** | `active_models.yaml` | models, states, transitions, required_fm, config *names* | numbers, formula text, eval |",
  750|         "| **HOW** | production JSON + `CRTConfig` | threshold values, TTLs, flags | FM math |",
  751|         "| **CODE** | `crt_engine_v2` + `features/*` | guards, enum, seed graph, callables | — |",
  752|         "",
  753|         "**No fourth YAML.** Surplus cleanup = strip/mark/ref — not a new registry file.",
  754|         "",
  755|         "## Summary counts",
  756|         "",
  757|         "| Metric | Value |",
  758|         "|---|---|",
  759|         f"| Detection numeric defaults (WHO) | {s['detection_default_count']} |",
  760|         f"| Threshold block entries (WHO) | {s['threshold_entry_count']} |",
  761|         f"| Active HOW ≠ WHO default drifts | {s['how_drift_count']} |",
  762|         f"| Formula-like prose paths (WHO) | {s['formula_prose_count']} |",
  763|         f"| State contracts (clean WHO) | {s['state_contract_count']} |",
  764|         f"| Contract field violations | {s['state_contract_field_violations']} |",
  765|         f"| Contract required_fm | {', '.join(s['contract_required_fm'])} |",
  766|         f"| Ontology FMs not in contracts | {s['ontology_fm_not_in_contracts_n']} |",
  767|         f"| Topology YAML≡code seed | {s['topology_yaml_code_equal']} |",
  768|         f"| Surplus records | {s['surplus_record_count']} |",
  769|         f"| Implementation candidates | {s['implementation_candidate_count']} |",
  770|         f"| P1 candidates | {', '.join(s['p1_candidates'])} |",
  771|         "",
  772|         "## Surplus records",
  773|         "",
  774|         "| ID | Class | Surplus | Owner | Runtime? | Risk | IC |",
  775|         "|---|---|---|---|---|---|---|",
  776|     ]
  777|     for r in doc["surplus_records"]:
  778|         lines.append(
  779|             f"| {r['id']} | {r['class']} | {r['surplus_layer']} | {r['owner_layer']} | "
  780|             f"{'Y' if r['runtime_consumed'] else 'N'} | {r['authority_risk']} | "
  781|             f"{r['implementation_candidate_id']} |"
  782|         )
  783|     lines.extend(
  784|         [
  785|             "",
  786|             "### Record detail (abridged)",
  787|             "",
  788|         ]
  789|     )
  790|     for r in doc["surplus_records"]:
  791|         lines.extend(
  792|             [
  793|                 f"#### {r['id']} — {r['class']}",
  794|                 "",
  795|                 f"- **Path:** `{r['path']}`",
  796|                 f"- **Evidence:** {r['evidence']}",
  797|                 f"- **Count:** {r.get('count')}",
  798|                 f"- **Candidate:** {r['implementation_candidate_id']}",
  799|                 "",
  800|             ]
  801|         )
  802| 
  803|     lines.extend(
  804|         [
  805|             "## Implementation-candidate ledger",
  806|             "",
  807|             "| ID | Priority | Action | Title | Parity? |",
  808|             "|---|---|---|---|---|",
  809|         ]
  810|     )
  811|     for c in doc["implementation_candidate_ledger"]:
  812|         lines.append(
  813|             f"| {c['id']} | {c['priority']} | {c['action']} | {c['title']} | "
  814|             f"{'Y' if c.get('parity_required') else 'N'} |"
  815|         )
  816|     lines.extend(
  817|         [
  818|             "",
  819|             "### Recommended order (docs-only first)",
  820|             "",
  821|             "1. **IC-008** — annotate WHO seed vs active HOW drifts (prevents session misread).",
  822|             "2. **IC-001 / IC-002** — mark or strip numeric defaults under detection/thresholds.",
  823|             "3. **IC-005 / IC-006** — keep topology dual load-bearing; mark graph JSON derived.",
  824|             "4. **IC-003 / IC-004** — guard/scoring prose → refs (after guard-registry design).",
  825|             "5. **IC-007** — HOW-lize hardcoded behavioral constants (config-first parity).",
  826|             "6. **IC-KEEP** — do not disturb clean `state_contracts`.",
  827|             "",
  828|             "## Positive controls",
  829|             "",
  830|         ]
  831|     )
  832|     for k, v in doc["positive_controls"].items():
  833|         lines.append(f"- `{k}`: **{v}**")
  834|     lines.extend(
  835|         [
  836|             "",
  837|             "## Explicit non-effects of this census",
  838|             "",
  839|         ]
  840|     )
  841|     for n in doc["non_effects"]:
  842|         lines.append(f"- {n}")
  843|     lines.extend(
  844|         [
  845|             "",
  846|             "## Regeneration",
  847|             "",
  848|             "```text",
  849|             "py -3.12 scripts/governance/three_authority_surplus_census.py --write",
  850|             "py -3.12 -m pytest tests/test_three_authority_surplus_census.py -q",
  851|             "```",
  852|             "",
  853|             "---",
  854|             "",
  855|             f"*Generated {doc['date']} by `scripts/governance/three_authority_surplus_census.py`.*",
  856|             "",
  857|         ]
  858|     )
  859|     return "\n".join(lines)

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


============================== PACKET D-0331#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0331#1/2 (tier D) - root scripts.governance.three_authority_surplus_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> _load_yaml -> _crt_config_defaults -> _norm -> _walk -> _formulaish -> write_artifacts
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.three_authority_surplus_census:scan  (scripts/governance/three_authority_surplus_census.py:103-728)  [WINDOW 103-452 of a 626-line function: names defined above line 103 are out of view - list them under Need to see, do not guess]
  103| def scan() -> dict[str, Any]:
  104|     """Pure scan — returns full census document as dict."""
  105|     from config_layer.crt_engine_v2 import CRTState, VALID_TRANSITIONS
  106|     from config_layer.production_config import get_active_version
  107|     from features.registry import load_ontology
  108| 
  109|     am_path = _REPO / "active_models.yaml"
  110|     ont_path = _REPO / "configs" / "formulas" / "market_ontology.yaml"
  111|     graph_path = _REPO / "docs" / "governance" / "crt_executable_state_graph.json"
  112| 
  113|     am = _load_yaml(am_path)
  114|     crt = am["crt"]["runtime"]
  115|     sc = crt.get("state_contracts") or {}
  116|     det = crt.get("detection") or {}
  117|     thr = crt.get("thresholds") or {}
  118|     scoring = crt.get("scoring") or {}
  119|     lifecycle = crt.get("lifecycle") or {}
  120|     cached = crt.get("cached_features_at_retest") or []
  121| 
  122|     ver = get_active_version()
  123|     prod_path = _REPO / "configs" / "production" / f"{ver}.json"
  124|     prod = json.loads(prod_path.read_text(encoding="utf-8"))
  125|     params = prod.get("params") or {}
  126|     crt_engine = prod.get("crt_engine") or {}
  127| 
  128|     code_defaults = _crt_config_defaults()
  129|     code_fields = set(code_defaults)
  130| 
  131|     # ── detection defaults ────────────────────────────────────────────────
  132|     det_defaults: list[dict[str, Any]] = []
  133|     for dname, block in det.items():
  134|         if not isinstance(block, dict):
  135|             continue
  136|         for k, v in (block.get("defaults") or {}).items():
  137|             code_def = code_defaults.get(k, None)
  138|             prod_val = params.get(k, crt_engine.get(k))
  139|             det_defaults.append(
  140|                 {
  141|                     "detection_state": dname,
  142|                     "key": k,
  143|                     "am_default": v,
  144|                     "crtconfig_default": code_def if k in code_fields else None,
  145|                     "on_crtconfig": k in code_fields,
  146|                     "prod_params": params.get(k),
  147|                     "prod_crt_engine": crt_engine.get(k),
  148|                     "active_how": prod_val,
  149|                     "am_equals_code_default": (
  150|                         k in code_fields and _norm(v) == _norm(code_def)
  151|                     ),
  152|                     "am_equals_active_how": (
  153|                         prod_val is not None and _norm(v) == _norm(prod_val)
  154|                     ),
  155|                 }
  156|             )
  157| 
  158|     # ── thresholds block ──────────────────────────────────────────────────
  159|     thr_rows: list[dict[str, Any]] = []
  160|     for k, spec in thr.items():
  161|         am_def = spec.get("default") if isinstance(spec, dict) else spec
  162|         code_def = code_defaults.get(k) if k in code_fields else None
  163|         prod_val = params.get(k, crt_engine.get(k))
  164|         thr_rows.append(
  165|             {
  166|                 "key": k,
  167|                 "am_default": am_def,
  168|                 "on_crtconfig": k in code_fields,
  169|                 "crtconfig_default": code_def,
  170|                 "prod_params": params.get(k),
  171|                 "prod_crt_engine": crt_engine.get(k),
  172|                 "active_how": prod_val,
  173|                 "am_equals_code_default": (
  174|                     k in code_fields
  175|                     and am_def is not None
  176|                     and _norm(am_def) == _norm(code_def)
  177|                 ),
  178|                 "am_equals_active_how": (
  179|                     prod_val is not None and _norm(am_def) == _norm(prod_val)
  180|                 ),
  181|             }
  182|         )
  183| 
  184|     how_drift = [
  185|         r
  186|         for r in thr_rows
  187|         if r["active_how"] is not None and not r["am_equals_active_how"]
  188|     ]
  189| 
  190|     # ── formula prose ─────────────────────────────────────────────────────
  191|     formula_paths: list[dict[str, str]] = []
  192|     for p, v in _walk(
  193|         {"detection": det, "scoring": scoring, "lifecycle": lifecycle}
  194|     ):
  195|         if isinstance(v, str) and _formulaish(v) and "file_line" not in p:
  196|             formula_paths.append({"path": f"crt.runtime.{p}", "text": v})
  197| 
  198|     # ── topology multi-home ───────────────────────────────────────────────
  199|     yaml_states = set(crt.get("state_list") or [])
  200|     code_states = {s.name for s in CRTState}
  201|     yaml_trans = {
  202|         k: set(v) for k, v in (crt.get("valid_transitions") or {}).items()
  203|     }
  204|     code_trans = {
  205|         s.name: {t.name for t in ts} for s, ts in VALID_TRANSITIONS.items()
  206|     }
  207|     graph_states: set[str] = set()
  208|     graph_exists = graph_path.is_file()
  209|     if graph_exists:
  210|         g = json.loads(graph_path.read_text(encoding="utf-8"))
  211|         graph_states = {s["name"] for s in g.get("states") or []}
  212| 
  213|     # ── state_contracts cleanliness ───────────────────────────────────────
  214|     allowed_sc = {"required_fm", "config_keys", "eligible_models"}
  215|     sc_violations: list[str] = []
  216|     contract_fm: set[str] = set()
  217|     contract_keys: set[str] = set()
  218|     for sid, body in sc.items():
  219|         if not isinstance(body, dict):
  220|             sc_violations.append(f"{sid}: not a mapping")
  221|             continue
  222|         extra = set(body) - allowed_sc
  223|         if extra:
  224|             sc_violations.append(f"{sid}: extra fields {sorted(extra)}")
  225|         for fm in body.get("required_fm") or []:
  226|             contract_fm.add(fm)
  227|         for k in body.get("config_keys") or []:
  228|             contract_keys.add(k)
  229| 
  230|     det_config_keys: set[str] = set()
  231|     for block in det.values():
  232|         if isinstance(block, dict):
  233|             det_config_keys |= set(block.get("config_keys") or [])
  234| 
  235|     thr_keys = set(thr.keys())
  236| 
  237|     # ── ontology ──────────────────────────────────────────────────────────
  238|     ont = load_ontology()
  239|     ontology_fm: set[str] = set()
  240|     for sec in ("primitives", "feature_compositions", "derived_metrics"):
  241|         for _name, spec in (ont.get(sec) or {}).items():
  242|             if isinstance(spec, dict) and spec.get("id"):
  243|                 ontology_fm.add(spec["id"])
  244| 
  245|     # ── cached features ───────────────────────────────────────────────────
  246|     cached_fm = [
  247|         row.get("fm_id")
  248|         for row in cached
  249|         if isinstance(row, dict) and row.get("fm_id")
  250|     ]
  251|     cached_names = [
  252|         row.get("feature")
  253|         for row in cached
  254|         if isinstance(row, dict) and row.get("feature")
  255|     ]
  256| 
  257|     # ── surplus records ───────────────────────────────────────────────────
  258|     records: list[dict[str, Any]] = []
  259| 
  260|     def add(
  261|         rid: str,
  262|         klass: str,
  263|         *,
  264|         surplus_layer: str,
  265|         owner_layer: str,
  266|         path: str,
  267|         evidence: str,
  268|         runtime_consumed: bool,
  269|         authority_risk: str,
  270|         candidate: dict[str, Any],
  271|         count: int | None = None,
  272|         details: Any = None,
  273|     ) -> None:
  274|         records.append(
  275|             {
  276|                 "id": rid,
  277|                 "class": klass,
  278|                 "surplus_layer": surplus_layer,
  279|                 "owner_layer": owner_layer,
  280|                 "path": path,
  281|                 "evidence": evidence,
  282|                 "runtime_consumed": runtime_consumed,
  283|                 "authority_risk": authority_risk,
  284|                 "count": count,
  285|                 "details": details,
  286|                 "implementation_candidate_id": candidate["id"],
  287|             }
  288|         )
  289| 
  290|     # IC definitions (ledger)
  291|     candidates: list[dict[str, Any]] = [
  292|         {
  293|             "id": "IC-001",
  294|             "title": "Mark/strip detection.defaults numeric block",
  295|             "action": "MARK_NON_AUTHORITATIVE_OR_STRIP",
  296|             "priority": "P1",
  297|             "touches": ["active_models.yaml crt.runtime.detection.*.defaults"],
  298|             "parity_required": True,
  299|             "runtime_impact": "none if currently unread (verify)",
  300|             "depends_on": [],
  301|             "note": "WHO must not own HOW numbers; keep config_keys names only",
  302|         },
  303|         {
  304|             "id": "IC-002",
  305|             "title": "Mark/strip crt.runtime.thresholds numeric defaults",
  306|             "action": "MARK_NON_AUTHORITATIVE_OR_STRIP",
  307|             "priority": "P1",
  308|             "touches": ["active_models.yaml crt.runtime.thresholds"],
  309|             "parity_required": True,
  310|             "runtime_impact": "none if unread; session-doc only today",
  311|             "depends_on": [],
  312|             "note": "Replace with key-name index pointing at HOW/CRTConfig",
  313|         },
  314|         {
  315|             "id": "IC-003",
  316|             "title": "Convert detection logic strings → closed guard IDs",
  317|             "action": "CONVERT_TO_GUARD_ID_REFS",
  318|             "priority": "P2",
  319|             "touches": ["active_models.yaml detection.*.logic*"],
  320|             "parity_required": True,
  321|             "runtime_impact": "none until dispatch phase; docs only first",
  322|             "depends_on": ["guard-registry phase"],
  323|             "note": "Never eval strings; Python registry remains executable",
  324|         },
  325|         {
  326|             "id": "IC-004",
  327|             "title": "Convert scoring formula prose → code/FM refs; optional HOW weights",
  328|             "action": "CONVERT_TO_REFS_OR_HOWLIZE",
  329|             "priority": "P2",
  330|             "touches": [
  331|                 "active_models.yaml scoring.raw_formula",
  332|                 "scoring.decay",
  333|                 "scoring.soft_conf_fusion",
  334|             ],
  335|             "parity_required": True,
  336|             "runtime_impact": "externalizing weights changes HOW surface only if wired",
  337|             "depends_on": [],
  338|             "note": "RiskScore 0.35/0.25/0.20/0.20 + soft-conf exponents are dual-homed",
  339|         },
  340|         {
  341|             "id": "IC-005",
  342|             "title": "Topology dual authority — keep parity or codegen seed",
  343|             "action": "KEEP_LOAD_BEARING_DUAL_OR_CODEGEN",
  344|             "priority": "P2",
  345|             "touches": [
  346|                 "active_models.yaml valid_transitions",
  347|                 "crt_engine_v2.VALID_TRANSITIONS",
  348|             ],
  349|             "parity_required": True,
  350|             "runtime_impact": "Phase-Topology already uses WHO graph; seed is baseline",
  351|             "depends_on": [],
  352|             "note": "Do not drop code seed without explicit approval",
  353|         },
  354|         {
  355|             "id": "IC-006",
  356|             "title": "Mark crt_executable_state_graph.json as DERIVED or re-pin",
  357|             "action": "MARK_DERIVED_OR_REGENERATE",
  358|             "priority": "P3",
  359|             "touches": ["docs/governance/crt_executable_state_graph.json"],
  360|             "parity_required": True,
  361|             "runtime_impact": "none (docs/tests only)",
  362|             "depends_on": [],
  363|             "note": "Third topology home; tests already pin to code",
  364|         },
  365|         {
  366|             "id": "IC-007",
  367|             "title": "Externalize hardcoded min_depth 0.1*ATR + RiskScore weights to HOW",
  368|             "action": "HOWLIZE_HARDCODED_BEHAVIORAL",
  369|             "priority": "P3",
  370|             "touches": [
  371|                 "crt_engine_v2 try_expansion_to_retest",
  372|                 "score_* weights",
  373|                 "production crt_engine",
  374|             ],
  375|             "parity_required": True,
  376|             "runtime_impact": "requires config keys + parity proof",
  377|             "depends_on": ["§6.5 config-first"],
  378|             "note": "Deferred gaps from matrix §11.6",
  379|         },
  380|         {
  381|             "id": "IC-008",
  382|             "title": "Annotate WHO defaults that disagree with active HOW params",
  383|             "action": "ANNOTATE_SEED_VS_ACTIVE_HOW",
  384|             "priority": "P1",
  385|             "touches": ["active_models thresholds/detection defaults", "params"],
  386|             "parity_required": False,
  387|             "runtime_impact": "docs only",
  388|             "depends_on": [],
  389|             "note": "body_ratio_min/params 0.65 vs WHO 0.70 etc. — prevent session misread",
  390|         },
  391|         {
  392|             "id": "IC-009",
  393|             "title": "Deduplicate detection.config_keys vs state_contracts.config_keys",
  394|             "action": "SINGLE_SOURCE_KEY_NAMES",
  395|             "priority": "P3",
  396|             "touches": ["detection.*.config_keys", "state_contracts"],
  397|             "parity_required": True,
  398|             "runtime_impact": "none if contracts remain loader authority",
  399|             "depends_on": [],
  400|             "note": "detection config_keys are strict subset of contracts today",
  401|         },
  402|         {
  403|             "id": "IC-010",
  404|             "title": "Optional used_by_states on ontology FMs (DESC only)",
  405|             "action": "OPTIONAL_DESC_TAG",
  406|             "priority": "P3",
  407|             "touches": ["market_ontology.yaml"],
  408|             "parity_required": False,
  409|             "runtime_impact": "none",
  410|             "depends_on": [],
  411|             "note": "Not surplus cleanup; navigation aid only",
  412|         },
  413|     ]
  414| 
  415|     add(
  416|         "SUR-001",
  417|         "NUMERIC_DEFAULT_IN_WHO",
  418|         surplus_layer="WHO",
  419|         owner_layer="HOW",
  420|         path="active_models.yaml crt.runtime.detection.*.defaults",
  421|         evidence=(
  422|             f"{len(det_defaults)} numeric defaults under detection blocks "
  423|             f"(displacement/expansion/retest/expired). Restate CRTConfig/HOW seeds; "
  424|             f"not loaded by state_contract_loader or Phase-Topology."
  425|         ),
  426|         runtime_consumed=False,
  427|         authority_risk="HIGH_DOC_DRIFT",
  428|         count=len(det_defaults),
  429|         details=det_defaults,
  430|         candidate=candidates[0],
  431|     )
  432|     add(
  433|         "SUR-002",
  434|         "NUMERIC_DEFAULT_IN_WHO",
  435|         surplus_layer="WHO",
  436|         owner_layer="HOW",
  437|         path="active_models.yaml crt.runtime.thresholds",
  438|         evidence=(
  439|             f"{len(thr_rows)} threshold entries with embedded default values. "
  440|             f"Mirror CRTConfig dataclass defaults; session readers may treat as runtime HOW."
  441|         ),
  442|         runtime_consumed=False,
  443|         authority_risk="HIGH_DOC_DRIFT",
  444|         count=len(thr_rows),
  445|         details={"keys": sorted(thr_keys), "how_drift_count": len(how_drift)},
  446|         candidate=candidates[1],
  447|     )
  448|     add(
  449|         "SUR-003",
  450|         "HOW_ACTIVE_VS_WHO_DEFAULT_DRIFT",
  451|         surplus_layer="WHO",
  452|         owner_layer="HOW",
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- scripts.governance.three_authority_surplus_census:render_md  scripts/governance/three_authority_surplus_census.py:731  `def render_md(doc: dict[str, Any]) -> str:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
add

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


============================== PACKET D-0331#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0331#2/2 (tier D) - root scripts.governance.three_authority_surplus_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> _load_yaml -> _crt_config_defaults -> _norm -> _walk -> _formulaish -> write_artifacts
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.three_authority_surplus_census:scan  (scripts/governance/three_authority_surplus_census.py:103-728)  [WINDOW 423-728 of a 626-line function: names defined above line 423 are out of view - list them under Need to see, do not guess]
  103| def scan() -> dict[str, Any]:
  104|     """Pure scan — returns full census document as dict."""
  105|     from config_layer.crt_engine_v2 import CRTState, VALID_TRANSITIONS
  106|     from config_layer.production_config import get_active_version
  107|     from features.registry import load_ontology
  108| 
  109|     am_path = _REPO / "active_models.yaml"
  ...
  423|             f"(displacement/expansion/retest/expired). Restate CRTConfig/HOW seeds; "
  424|             f"not loaded by state_contract_loader or Phase-Topology."
  425|         ),
  426|         runtime_consumed=False,
  427|         authority_risk="HIGH_DOC_DRIFT",
  428|         count=len(det_defaults),
  429|         details=det_defaults,
  430|         candidate=candidates[0],
  431|     )
  432|     add(
  433|         "SUR-002",
  434|         "NUMERIC_DEFAULT_IN_WHO",
  435|         surplus_layer="WHO",
  436|         owner_layer="HOW",
  437|         path="active_models.yaml crt.runtime.thresholds",
  438|         evidence=(
  439|             f"{len(thr_rows)} threshold entries with embedded default values. "
  440|             f"Mirror CRTConfig dataclass defaults; session readers may treat as runtime HOW."
  441|         ),
  442|         runtime_consumed=False,
  443|         authority_risk="HIGH_DOC_DRIFT",
  444|         count=len(thr_rows),
  445|         details={"keys": sorted(thr_keys), "how_drift_count": len(how_drift)},
  446|         candidate=candidates[1],
  447|     )
  448|     add(
  449|         "SUR-003",
  450|         "HOW_ACTIVE_VS_WHO_DEFAULT_DRIFT",
  451|         surplus_layer="WHO",
  452|         owner_layer="HOW",
  453|         path="params / crt_engine vs crt.runtime.thresholds|detection.defaults",
  454|         evidence=(
  455|             f"{len(how_drift)} keys where active production value ≠ WHO declared default "
  456|             f"(e.g. body_ratio_min params=0.65 vs WHO 0.70). Runtime follows HOW when loaded."
  457|         ),
  458|         runtime_consumed=False,
  459|         authority_risk="HIGH_SESSION_MISREAD",
  460|         count=len(how_drift),
  461|         details=how_drift,
  462|         candidate=candidates[7],
  463|     )
  464|     add(
  465|         "SUR-004",
  466|         "FORMULA_PROSE_IN_WHO",
  467|         surplus_layer="WHO",
  468|         owner_layer="CODE_OR_WHAT",
  469|         path="active_models.yaml crt.runtime.detection|scoring logic strings",
  470|         evidence=(
  471|             f"{len(formula_paths)} formula-like prose strings in detection/scoring. "
  472|             f"Not executable; risk of dual-math narrative vs candle_math/derived_math/code."
  473|         ),
  474|         runtime_consumed=False,
  475|         authority_risk="MEDIUM_DOC_DRIFT",
  476|         count=len(formula_paths),
  477|         details=formula_paths,
  478|         candidate=candidates[2],
  479|     )
  480|     add(
  481|         "SUR-005",
  482|         "SCORING_WEIGHTS_IN_WHO",
  483|         surplus_layer="WHO",
  484|         owner_layer="CODE",
  485|         path="active_models.yaml crt.runtime.scoring",
  486|         evidence=(
  487|             "raw_formula embeds 0.35/0.25/0.20/0.20; soft_conf G^0.70×C^0.30; "
  488|             "decay exp(-0.05×…). Parallel to code hardcodes; no FM ids."
  489|         ),
  490|         runtime_consumed=False,
  491|         authority_risk="MEDIUM_DOC_DRIFT",
  492|         count=3,
  493|         details={
  494|             "raw_formula": scoring.get("raw_formula"),
  495|             "decay": scoring.get("decay"),
  496|             "soft_conf_fusion": scoring.get("soft_conf_fusion"),
  497|         },
  498|         candidate=candidates[3],
  499|     )
  500|     add(
  501|         "SUR-006",
  502|         "DUAL_TOPOLOGY_LOAD_BEARING",
  503|         surplus_layer="WHO+CODE",
  504|         owner_layer="WHO_RUNTIME_GRAPH+CODE_SEED",
  505|         path="valid_transitions ↔ VALID_TRANSITIONS",
  506|         evidence=(
  507|             f"YAML transitions parity with code seed: {yaml_trans == code_trans}. "
  508|             f"Phase-Topology injects WHO graph into StateMachine; module dict remains seed. "
  509|             f"state_list==CRTState: {yaml_states == code_states}."
  510|         ),
  511|         runtime_consumed=True,
  512|         authority_risk="LOW_IF_PARITY_ENFORCED",
  513|         count=len(yaml_states),
  514|         details={
  515|             "yaml_states": sorted(yaml_states),
  516|             "code_states": sorted(code_states),
  517|             "transitions_equal": yaml_trans == code_trans,
  518|             "states_equal": yaml_states == code_states,
  519|         },
  520|         candidate=candidates[4],
  521|     )
  522|     add(
  523|         "SUR-007",
  524|         "TRIPLE_TOPOLOGY_ARTIFACT",
  525|         surplus_layer="DOCS",
  526|         owner_layer="CODE",
  527|         path="docs/governance/crt_executable_state_graph.json",
  528|         evidence=(
  529|             f"Third topology home exists={graph_exists}; "
  530|             f"states match state_list: {graph_states == yaml_states if graph_exists else None}. "
  531|             f"Pinned by tests/test_crt_executable_state_graph.py."
  532|         ),
  533|         runtime_consumed=False,
  534|         authority_risk="LOW_TEST_PINNED",
  535|         count=len(graph_states) if graph_exists else 0,
  536|         details={"graph_exists": graph_exists, "states_match": graph_states == yaml_states},
  537|         candidate=candidates[5],
  538|     )
  539|     add(
  540|         "SUR-008",
  541|         "HARDCODED_BEHAVIORAL_IN_CODE",
  542|         surplus_layer="CODE",
  543|         owner_layer="SHOULD_BE_HOW",
  544|         path="crt_engine_v2 min_depth=0.1*ATR; RiskScore weights",
  545|         evidence=(
  546|             "detection.retest.min_depth prose '0.1 × ATR' and scoring weights lack production "
  547|             "keys — behavioral constants frozen in code (matrix §11.6 deferred gaps)."
  548|         ),
  549|         runtime_consumed=True,
  550|         authority_risk="MEDIUM_CONFIG_FIRST_GAP",
  551|         count=2,
  552|         details={
  553|             "min_depth_prose": (det.get("retest") or {}).get("min_depth"),
  554|             "adaptive_ceiling_prose": (det.get("retest") or {}).get("adaptive_ceiling"),
  555|         },
  556|         candidate=candidates[6],
  557|     )
  558|     add(
  559|         "SUR-009",
  560|         "KEY_NAME_REDUNDANCY",
  561|         surplus_layer="WHO",
  562|         owner_layer="WHO_STATE_CONTRACTS",
  563|         path="detection.*.config_keys vs state_contracts.*.config_keys",
  564|         evidence=(
  565|             f"detection config_keys ({len(det_config_keys)}) are subset of "
  566|             f"state_contracts config_keys ({len(contract_keys)}). "
  567|             f"detection_only={sorted(det_config_keys - contract_keys)}; "
  568|             f"intersection_n={len(det_config_keys & contract_keys)}."
  569|         ),
  570|         runtime_consumed=False,
  571|         authority_risk="LOW",
  572|         count=len(det_config_keys),
  573|         details={
  574|             "detection_config_keys": sorted(det_config_keys),
  575|             "contract_config_keys_n": len(contract_keys),
  576|             "intersection": sorted(det_config_keys & contract_keys),
  577|         },
  578|         candidate=candidates[8],
  579|     )
  580|     add(
  581|         "SUR-010",
  582|         "THRESHOLDS_NOT_IN_STATE_CONTRACTS",
  583|         surplus_layer="WHO_INDEX_GAP",
  584|         owner_layer="HOW",
  585|         path="thresholds keys absent from state_contracts.config_keys",
  586|         evidence=(
  587|             f"{len(thr_keys - contract_keys)} threshold keys not listed on any state contract "
  588|             f"(still on CRTConfig / crt_engine). Not surplus ownership — coverage gap in WHO contracts."
  589|         ),
  590|         runtime_consumed=False,
  591|         authority_risk="LOW_NAVIGATION",
  592|         count=len(thr_keys - contract_keys),
  593|         details={"keys": sorted(thr_keys - contract_keys)},
  594|         candidate=candidates[1],
  595|     )
  596|     add(
  597|         "SUR-011",
  598|         "CLEAN_STATE_CONTRACTS",
  599|         surplus_layer="NONE",
  600|         owner_layer="WHO",
  601|         path="active_models.yaml crt.runtime.state_contracts",
  602|         evidence=(
  603|             f"9 state contracts; allowed fields only; violations={sc_violations or 'none'}; "
  604|             f"required_fm={sorted(contract_fm)}; no numeric thresholds in contracts."
  605|         ),
  606|         runtime_consumed=True,
  607|         authority_risk="NONE_POSITIVE_CONTROL",
  608|         count=len(sc),
  609|         details={
  610|             "states": sorted(sc.keys()),
  611|             "required_fm": sorted(contract_fm),
  612|             "violations": sc_violations,
  613|             "cached_fm_ids": cached_fm,
  614|             "cached_feature_names": cached_names,
  615|         },
  616|         candidate={
  617|             "id": "IC-KEEP",
  618|             "title": "Keep state_contracts as WHO dependency authority",
  619|             "action": "KEEP",
  620|             "priority": "P0",
  621|             "touches": ["state_contracts"],
  622|             "parity_required": True,
  623|             "runtime_impact": "already load-bearing",
  624|             "depends_on": [],
  625|             "note": "Positive control — not surplus",
  626|         },
  627|     )
  628|     add(
  629|         "SUR-012",
  630|         "ONTOLOGY_FM_NOT_IN_CONTRACTS",
  631|         surplus_layer="NONE",
  632|         owner_layer="WHAT",
  633|         path="market_ontology.yaml FM ids without state_contracts.required_fm",
  634|         evidence=(
  635|             f"{len(ontology_fm - contract_fm)} ontology FMs not declared on CRT state contracts. "
  636|             f"Not surplus; optional navigation (used_by_states DESC)."
  637|         ),
  638|         runtime_consumed=False,
  639|         authority_risk="NONE",
  640|         count=len(ontology_fm - contract_fm),
  641|         details={"fm_ids": sorted(ontology_fm - contract_fm)},
  642|         candidate=candidates[9],
  643|     )
  644| 
  645|     # attach IC-KEEP to candidates list for ledger completeness
  646|     candidates_out = candidates + [
  647|         {
  648|             "id": "IC-KEEP",
  649|             "title": "Keep state_contracts as WHO dependency authority",
  650|             "action": "KEEP",
  651|             "priority": "P0",
  652|             "touches": ["state_contracts"],
  653|             "parity_required": True,
  654|             "runtime_impact": "already load-bearing",
  655|             "depends_on": [],
  656|             "note": "Positive control — not surplus",
  657|         }
  658|     ]
  659| 
  660|     summary = {
  661|         "detection_default_count": len(det_defaults),
  662|         "threshold_entry_count": len(thr_rows),
  663|         "how_drift_count": len(how_drift),
  664|         "formula_prose_count": len(formula_paths),
  665|         "state_contract_count": len(sc),
  666|         "state_contract_field_violations": len(sc_violations),
  667|         "contract_required_fm": sorted(contract_fm),
  668|         "contract_config_keys_n": len(contract_keys),
  669|         "ontology_fm_n": len(ontology_fm),
  670|         "ontology_fm_not_in_contracts_n": len(ontology_fm - contract_fm),
  671|         "topology_yaml_code_equal": yaml_trans == code_trans and yaml_states == code_states,
  672|         "surplus_record_count": len(records),
  673|         "implementation_candidate_count": len(candidates_out),
  674|         "p1_candidates": [c["id"] for c in candidates_out if c.get("priority") == "P1"],
  675|     }
  676| 
  677|     doc = {
  678|         "schema": SCHEMA,
  679|         "census_id": CENSUS_ID,
  680|         "date": CENSUS_DATE,
  681|         "status": "CENSUS_ONLY",
  682|         "authority": "observational — grants no enablement, promotion, or topology change",
  683|         "non_effects": [
  684|             "no runtime code change",
  685|             "no YAML/formula/config mutation by this census",
  686|             "no behavior change",
  687|             "no fourth YAML recommended",
  688|         ],
  689|         "authority_model": {
  690|             "WHAT": {
  691|                 "home": "configs/formulas/market_ontology.yaml",
  692|                 "owns": "FM identity, formula meaning, impl bindings, depends_on",
  693|             },
  694|             "WHO": {
  695|                 "home": "active_models.yaml",
  696|                 "owns": "model selection, state identities, transitions, required_fm, config key names, eligible_models",
  697|                 "must_not_own": "numeric thresholds, formula text, eval expressions",
  698|             },
  699|             "HOW": {
  700|                 "home": f"configs/production/{ver}.json (+ CRTConfig fields)",
  701|                 "owns": "threshold values, TTLs, flags, paths",
  702|             },
  703|             "CODE": {
  704|                 "home": "src/config_layer/crt_engine_v2.py (+ features/*)",
  705|                 "owns": "executable guards, CRTState enum, VALID_TRANSITIONS seed, formula callables",
  706|             },
  707|         },
  708|         "active_version": ver,
  709|         "surfaces_scanned": {
  710|             "who": str(am_path.as_posix()),
  711|             "what": str(ont_path.as_posix()),
  712|             "how_production": str(prod_path.as_posix()),
  713|             "how_schema": "CRTConfig fields in src/config_layer/crt_engine_v2.py",
  714|             "topology_seed": "VALID_TRANSITIONS",
  715|             "topology_artifact": str(graph_path.as_posix()),
  716|         },
  717|         "summary": summary,
  718|         "surplus_records": records,
  719|         "implementation_candidate_ledger": candidates_out,
  720|         "positive_controls": {
  721|             "state_contracts_ids_only": len(sc_violations) == 0,
  722|             "required_fm_in_ontology": contract_fm <= ontology_fm,
  723|             "contract_keys_on_crtconfig": contract_keys <= code_fields,
  724|             "cached_features_use_fm_ids": set(cached_fm) <= {"FM-010", "FM-027", "FM-028"}
  725|             or set(cached_fm) == {"FM-027", "FM-010", "FM-028"},
  726|         },
  727|     }
  728|     return doc
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- scripts.governance.three_authority_surplus_census:render_md  scripts/governance/three_authority_surplus_census.py:731  `def render_md(doc: dict[str, Any]) -> str:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
add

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


============================== PACKET D-0332 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0332 (tier D) - root scripts.governance.update_registry:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.update_registry:main  (scripts/governance/update_registry.py:26-61)
   26| def main() -> int:
   27|     ap = argparse.ArgumentParser(description="Append an updated registry line")
   28|     ap.add_argument("--registry", default=str(REGISTRY))
   29|     ap.add_argument("--component", required=True, help="component id, e.g. RISK-002")
   30|     ap.add_argument("--status", choices=sorted(STATUS_ENUM))
   31|     ap.add_argument("--notes")
   32|     ap.add_argument("--add-finding", action="append", default=[], help="append an F-NNN to findings")
   33|     args = ap.parse_args()
   34| 
   35|     reg = FrameworkRegistry()
   36|     reg.load(args.registry)
   37|     try:
   38|         current = reg.get(args.component)
   39|     except KeyError:
   40|         print(f"ERROR: no component {args.component!r} in {args.registry}")
   41|         return 1
   42| 
   43|     updated = dict(current)
   44|     if args.status:
   45|         updated["status"] = args.status
   46|     if args.notes:
   47|         updated["notes"] = args.notes
   48|     if args.add_finding:
   49|         updated["findings"] = sorted(set(updated.get("findings", []) + args.add_finding))
   50|     updated["last_validated"] = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
   51| 
   52|     reg.append(updated)  # validates + appends (append-only)
   53|     errors = reg.validate_all()
   54|     if errors:
   55|         print(f"WARNING: appended, but registry now has {len(errors)} validation error(s):")
   56|         for e in errors:
   57|             print(f"  {e}")
   58|         return 1
   59|     print(f"appended update for {args.component}: status={updated['status']} "
   60|           f"last_validated={updated['last_validated']}")
   61|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- governance.framework_registry:FrameworkRegistry.__init__  src/governance/framework_registry.py:102  `def __init__(self, path: "Path | str | None" = None) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate_all[5]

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

