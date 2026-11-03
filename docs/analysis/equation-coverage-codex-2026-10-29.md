# Equation coverage: Codex parallel review — 2026-10-29

Snapshot UTC: 2026-10-28T22:13:42.776440+00:00
HEAD: d23701efbcc24b2f129cefc9556b3f2c8a2490a0
Status: DRAFT source map. Global construction completion BLOCKED by baseline citation failures and concurrent governed changes. No semantic or economic certification.

## Scope

The user directed this lane to follow the Claude discussion and work in parallel on equation coverage. This lane creates isolated analysis artifacts; it does not edit Claude's working script/specification, shared inventory, ledgers, bug rows, concepts, configs or runtime source. No backtest or new executable script is introduced.
The 13 term labels remain a draft index. Their number order does not assert identical execution order on both paths. Backtest CRT geometry precedes post-open scoring veto; live hook scoring precedes the live planner.

## Verified claim table

| Claim | Verdict | Evidence |
|---|---|---|
| 13 draft terms map to 31 selected current source entry points | CONFIRMED | AST locations and source SHA256 in companion JSON |
| 29 anchors are inventoried and join 24 unique flows | CONFIRMED | Hash-bound functions.json and flows.json |
| 26 inventoried anchors differ in current start/end ranges | CONFIRMED | AST-range comparison; semantic change is not inferred |
| Historical CROSSCHECKED/TESTED means current semantic verification | UNVERIFIABLE | Inventory has no reviewed function-body hash |
| Existing run has 3578 bars, one rejected candidate, zero accepted trades | CONFIRMED | Summary, event and trace artifacts |
| Equation validation is complete | REFUTED | T07 missing, T06/T08 classification defects and accepted-trade TODO checks |

## Term-to-coverage map

Selected entry points only, not an exhaustive partition or semantic coverage percentage. Shared flows must not be double-counted.

| Term | Draft role / path | Current entry points | Existing flows | Range drift |
|---|---|---|---|---|
| EQ-T01 | Bars in / B,L | [CandleLoader.stream](../../src/runtime/backtest_v2.py#L1082); [load](../../src/data_ingestion/corpus_store.py#L707) | A-0253, B-0014 | 2 |
| EQ-T02 | Features / B,L | [FeaturePipeline.run](../../src/features/feature_pipeline.py#L1610); [FeatureStore.process](../../src/core/feature_store.py#L80) | A-0088, A-0170 | 1 |
| EQ-T03 | Parent / HTF input / B | [HTFBuilder.push](../../src/runtime/crt_bar_driver.py#L88); [ParentCRTFeed.push](../../src/runtime/parent_crt_feed.py#L123); [CRTBarDriver.advance](../../src/runtime/crt_bar_driver.py#L328) | A-0021, A-0272, A-0300 | 2 |
| EQ-T04 | CRT state / B; live shadow | [CRTBarDriver.process](../../src/runtime/crt_bar_driver.py#L390); [CRTEngine.process_candle](../../src/config_layer/crt_engine_v2.py#L3848) | A-0275 | 2 |
| EQ-T05 | CRT approval / B | [UltronRiskEngine.compute_score](../../src/config_layer/crt_engine_v2.py#L2246); [UltronRiskEngine.approve](../../src/config_layer/crt_engine_v2.py#L2427) | A-0017 | 2 |
| EQ-T06 | Trade geometry / plan / B,L | [ExecutionEngine.build_trade](../../src/config_layer/crt_engine_v2.py#L2663); [ExecutionPlannerV1_2.plan](../../src/config_layer/execution_planner.py#L191) | A-0022, A-0287 | 2 |
| EQ-T07 | Post-open vetoes / B | [BacktestRunner.run](../../src/runtime/backtest_v2.py#L3176); [FeatureMonitor.detect_drift_severity](../../src/features/feature_monitor.py#L183) | A-0263, A-0274 | 2 |
| EQ-T08 | Strategy signals / B,L | [StrategyBarObserver.observe](../../src/strategies/bar_observer.py#L41) (not inventoried); [StrategyOrchestrator.compute](../../src/strategies/strategy_orchestrator.py#L277); [StrategyOrchestrator._aggregate](../../src/strategies/strategy_orchestrator.py#L309) | A-0319 | 2 |
| EQ-T09 | Fusion and decision / B,L | [EngineRunner.run](../../src/core/engine_runner.py#L649); [FusionEngine.compute](../../src/core/fusion_engine.py#L336); [FusionEngine.evaluate](../../src/core/fusion_engine.py#L625); [ConvergenceController.apply](../../src/core/convergence_controller.py#L176); [DecisionEngine.evaluate](../../src/core/decision_engine.py#L138) | A-0081, A-0082, A-0086, A-0091 | 5 |
| EQ-T10 | Live advisory scoring / L | [LiveEngine.process](../../src/engines/live_engine.py#L849) | A-0123 | 1 |
| EQ-T11 | Risk and sizing / B,L | [CapitalCurve.position_size](../../src/runtime/backtest_v2.py#L739); [size_trade_lots](../../src/core/position_sizing.py#L101); [UltronRiskGateWrapper.evaluate](../../src/core/ultron_risk_gate_wrapper.py#L92) | A-0113, A-0114, A-0254 | 2 |
| EQ-T12 | Position life / B,L | [ExecutionEngine.update_trade](../../src/config_layer/crt_engine_v2.py#L2821); [LiveRailOrchestrator.settle_paper_trade](../../src/runtime/live_rail_orchestrator.py#L259) (not inventoried) | A-0014 | 1 |
| EQ-T13 | Outcome and account / B,L | [TradeJournal.on_trade_closed](../../src/runtime/backtest_v2.py#L1402); [CapitalCurve.apply_trade](../../src/runtime/backtest_v2.py#L759) | A-0255 | 2 |

Full JSON includes AST/source hashes, inventory ranges, recorded ledger statuses and flow-linked issue IDs. A flow issue is review context, not proof of a defect in every selected function.

## Run evidence and limits

Artifact root: results/equation_validation/2026-10-28/run_20261028_220044_XAUUSD__20260802..20260924_v2_htfcrt_2026_08_7de09f62
Report run ID: run_20261028_220044. Trace run ID: lt_20261028_220046_XAUUSD. Preserve the explicit binding between both.
Read directly: 7005 trace rows; L3 has 3499 PASS and 1 REJECT, L4 has 3500 PASS, L5/L6 each have 1 REJECT, L7 has 1 NOT_REACHED. L3/L4 unique bar-index/timestamp sets match in this sample. One rejection: engine_runner:decision:weak_setup; zero accepted trades.
Generated check statuses: 9 PASS, 1 FAIL, 6 NOT_REACHED. These are script results, not semantic certification. The FAIL is under a proposed engine-release goal. This lane did not rerun the backtest.
Trace records commit plus tree_dirty=true and identity records CRT component hashes. Current source hashes are a later snapshot; they do not prove identity of the entire dirty runtime tree.

## Completion tasks

Local EQC IDs are review tasks, not concept contracts. All remain OPEN. Correct report classification and attribution before behavioral changes.

| ID | Terms | Category | Observation and next action |
|---|---|---|---|
| EQC-01 | EQ-T06 | CONFIRMED DEFECT | Report classifies the whole T06 as NOT_REACHED because the live planner is absent. T06 also includes CRT-built geometry; TRADE_OPENED metadata records entry, stop and targets. **Next:** Separate CRT geometry from the unreachable live-planner subpath. |
| EQC-02 | EQ-T08 | CONFIRMED DEFECT | Missing strategy trace layer is reported as NOT_REACHED. Current source calls StrategyBarObserver into StrategyOrchestrator; execution for this exact run remains UNVERIFIED. **Next:** Record UNVERIFIED until run/bar-bound strategy evidence is available; missing observation cannot establish unreachable code. |
| EQC-03 | EQ-T07 | TEST / CONTRACT GAP | The generated report has no T07 row; grouped T07/T09 source comments emit T09 rows only. **Next:** Expose post-open drift/P5 checks under T07 with appropriate evidence and status. |
| EQC-04 | EQ-T08, EQ-T12 | TEST / CONTRACT GAP | StrategyBarObserver.observe and LiveRailOrchestrator.settle_paper_trade exist in current AST but not in the stored function inventory. **Next:** Refresh through the existing inventory owner and workflow, then join flow IDs; do not hand-edit generated inventory. |
| EQC-05 | EQ-T01, EQ-T02, EQ-T03, EQ-T04, EQ-T05, EQ-T06, EQ-T07, EQ-T08, EQ-T09, EQ-T10, EQ-T11, EQ-T12, EQ-T13 | INSUFFICIENT EVIDENCE | 26 of 29 inventoried selected entry points have different current start/end ranges. The inventory has no body hashes; matching lines also do not prove unchanged bodies. **Next:** Retain ledger statuses as history; recheck current source/contract evidence before claiming semantic coverage. |
| EQC-06 | EQ-T11, EQ-T12, EQ-T13 | INSUFFICIENT EVIDENCE | Run accepted zero trades. Accepted-trade validations are NOT_REACHED; script uses TODO when approved trades are present. **Next:** Implement checks against existing authorities, then use approved bounded successful-trade evidence. |
| EQC-07 | EQ-T09 | INSUFFICIENT EVIDENCE | Report measures 26 EXECUTION bars after veto and labels FAIL under an explicitly proposed release goal. That measurement alone does not establish an accepted reset requirement. **Next:** Verify sequence and settle intended veto/state contract before changing behavior. |

## Chronological audit

The companion audit.jsonl is a scoped chronological evidence extract, not a replacement for existing repository logs. It preserves source UUIDs and original timestamps. Historical events are marked backfilled with their later recorded_at time; tool calls alone are attempts. Future corrections append an event referencing the earlier event_id. Runtime changes still use the existing construction protocol.

| Occurred (IST) | Event | Actor | Record |
|---|---|---|---|
| 2026-10-29 02:36:01 | EQ-AUDIT-0001 / USER_INSTRUCTION | user | User submitted equation completion report for review. |
| 2026-10-29 02:41:23 | EQ-AUDIT-0002 / CLAUDE_REPORT | assistant | **Verdict: the report overclaims. Both files exist, and they compile and run. But the module isn't a faithful model of the system, and its central idea (that fused score drives the |
| 2026-10-29 02:59:20 | EQ-AUDIT-0003 / USER_INSTRUCTION | user | Whayvis forbid explain again See if we can add numbering to semantic meaning that is goal Because for later llm closure fir reasoning.  List out all issues you listed in flow and a |
| 2026-10-29 03:00:20 | EQ-AUDIT-0004 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\docs\architecture\execution_state_equation.md |
| 2026-10-29 03:05:04 | EQ-AUDIT-0005 / USER_INSTRUCTION | user | What does invented transition table has  |
| 2026-10-29 03:07:47 | EQ-AUDIT-0006 / USER_INSTRUCTION | user | Whats your recommendation  |
| 2026-10-29 03:10:56 | EQ-AUDIT-0007 / USER_INSTRUCTION | user | Yes to design equation i has some many designs incorporated in codebase those you can find few imolemented in codebase  We need to revise those   That's why I am doing coverage ana |
| 2026-10-29 03:14:05 | EQ-AUDIT-0008 / USER_INSTRUCTION | user | And docs may be stale we need to have evidence eeports that you will get only from code   And we need to work on design completion tasks  Otherwise over engineering would happen |
| 2026-10-29 03:16:21 | EQ-AUDIT-0009 / USER_INSTRUCTION | user | 1  Start 2 add in both what would happen ?discuss |
| 2026-10-29 03:17:55 | EQ-AUDIT-0010 / CLAUDE_REPORT | assistant | Below is the draft term list. It's traced from code only: I followed the actual calls in `backtest_v2.py`, `live_engine_hook.py`, `live_engine.py`, `live_rail_orchestrator.py` and  |
| 2026-10-29 03:19:12 | EQ-AUDIT-0011 / USER_INSTRUCTION | user | But to make quick  Lets bring globe smaller  If we design proper its all about equation   So a small dynamic script  That will execute results and bring values for equations as val |
| 2026-10-29 03:21:20 | EQ-AUDIT-0012 / USER_INSTRUCTION | user | 1 approved 2 recent tow months of xauusd |
| 2026-10-29 03:22:26 | EQ-AUDIT-0013 / CHANGE_ATTEMPT | assistant | Write D:\Tradelatest\scripts\analysis\equation_validation.py |
| 2026-10-29 03:29:12 | EQ-AUDIT-0014 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\scripts\analysis\equation_validation.py |
| 2026-10-29 03:29:16 | EQ-AUDIT-0015 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\scripts\analysis\equation_validation.py |
| 2026-10-29 03:29:18 | EQ-AUDIT-0016 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\scripts\analysis\equation_validation.py |
| 2026-10-29 03:29:22 | EQ-AUDIT-0017 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\scripts\analysis\equation_validation.py |
| 2026-10-29 03:31:45 | EQ-AUDIT-0018 / CLAUDE_REPORT | assistant | Ran clean on 3,578 bars (2026-08-02 → 09-24, UTC), with no corpus swap. Now reading what the run wrote, and pulling this run's rows out of the shared layer-trace file (read-only). |
| 2026-10-29 03:33:12 | EQ-AUDIT-0019 / CLAUDE_REPORT | assistant | Now writing the check step. |
| 2026-10-29 03:33:41 | EQ-AUDIT-0020 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\scripts\analysis\equation_validation.py |
| 2026-10-29 03:33:42 | EQ-AUDIT-0021 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\scripts\analysis\equation_validation.py |
| 2026-10-29 03:35:08 | EQ-AUDIT-0022 / CLAUDE_REPORT | assistant | Registering the script: fixing the category (the registry has no `ANALYSIS`, so I'm using `DIAGNOSTIC`), then reseeding. |
| 2026-10-29 03:39:42 | EQ-AUDIT-0023 / CHANGE_ATTEMPT | assistant | Edit D:\Tradelatest\docs\architecture\execution_state_equation.md |
| 2026-10-29 03:43:42 | EQ-AUDIT-0024 / SOURCE_AND_ARTIFACT_REVIEW | codex | Mapped 13 draft terms, 31 source entry points, 29 inventory entries and 24 unique flows; inspected existing run; recorded EQC-01..07; baseline 16 passed/1 failed. |

## Validation and continuation

Pre-write doc baseline: 16 passed, 1 failed, 1 warning. Existing citation failures: active_models.yaml:55, docs/architecture/entry-exit-map.md:44, docs/topics/scoring-engines.md:37. No adjacent citation repair is included.
DOCUMENTATION_ONLY impact/completion manifests govern this artifact. See companion validation JSON for actual mechanically executed results. Concurrent source/config changes remain undeclared by this lane and block global completion.
Next: review EQC-01..03 with the report owner; refresh inventory through its owner for EQC-04; preserve source-bound review evidence. Accepted-trade checks need bounded approved evidence and canonical authorities.
