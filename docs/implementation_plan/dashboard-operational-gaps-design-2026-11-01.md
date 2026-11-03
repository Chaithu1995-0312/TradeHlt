# Dashboard operational gaps — verification and design

Date: 2026-11-01, Asia/Calcutta. Original status: DESIGN ONLY. Implementation follow-up: built locally on user instruction; see the [operations guide](../../ui_kits/crt_dashboard/README.md) for the implemented scope and limits. Repository-wide validation remains blocked by shared-tree governance issues.
Scope: CRT dashboard and its backend integrations. Source inspection establishes code presence and wiring, not current operational health or market performance. No agent tasks, market sessions, orders, kill-switch changes or config changes were executed for this review.

## 1. Verified claims

| # | Claim | Verdict | Primary-source evidence and check |
|---|---|---|---|
| 1 | No buy-and-hold comparison | CONFIRMED for the dashboard; REFUTED as an absolute repository claim | Search of the dashboard sources, build inputs and result APIs found no matched buy-and-hold presentation. Executive displays cumulative trade R, not a comparable passive account curve (`ui_kits/crt_dashboard/page0_executive.jsx:60`, `src/control_plane/dashboard_api.py:1113`). A research helper already computes fixed-horizon passive exposure in R (`src/research/oracle/exit_analysis.py:118`); that is not a full-window cash-equity benchmark. |
| 2 | No agents acting through tools | REFUTED repository-wide; dashboard integration gap CONFIRMED | `src/agent/agent_core.py:136` builds and dispatches plans; `src/agent/executor.py:56` checks permissions and calls the registered handler; `src/agent/tool_registry.py:24` defines tool metadata. `ui_kits/crt_dashboard/intelligenceEvidence.jsx:29` displays recorded transitions. The separate control-plane AgentPanel reads findings/audits and points to the CLI (`ui_kits/control_plane/AgentPanel.jsx:138`). Server exposes audit/findings and finding synthesis, not a dashboard task/approval lifecycle (`src/control_plane/server.py:1873`, `src/control_plane/server.py:2334`). This review does not establish that an agent is currently running. |
| 3 | No real paper trading, only saved-backtest replay | CONFIRMED as a missing forward-paper dashboard workflow; the saved-only explanation is REFUTED | Fresh research can use reviewed corpus date windows (`src/control_plane/research_execution.py:251`, `ui_kits/crt_dashboard/researchRecords.jsx:161`). Paper order routing and settlement exist separately (`src/live/order_manager.py:42`, `src/runtime/live_rail_orchestrator.py:265`). The paper executor uses deterministic full fills; settlement is externally priced, not an automatic market-driven exit simulator. A market-port factory includes Binance (`src/inout/live_rail/factory.py:16`). No forward-paper session controls were found in the dashboard build/API surface. |
| 4 | Kill switch is only a status display with no trip button | CONFIRMED for the dashboard; REFUTED for backend enforcement being entirely absent | Runtime/System render observations (`ui_kits/crt_dashboard/runtimeEvidence.jsx:1`, `ui_kits/crt_dashboard/systemOverview.jsx:1`); observation API reads a file (`src/control_plane/dashboard_observability.py:49`). No trip endpoint appears in the server POST routes (`src/control_plane/server.py:2184`). Automatic loss trips and blocking checks exist (`src/uat/kill_switch.py:103`, `src/runtime/live_engine_hook.py:1476`, `src/core/ultron_risk_gate.py:291`). |

Additional verified constraints:

- Active pointer is `v2_htfcrt_2026_08`. Its JSON has no `live_rail` section at inspection time. Existing adapters do not establish an active paper session.
- The rail configuration restricts supported timeframes to M15 and refuses MT5 order routing (`src/inout/live_rail/config.py:17`, `src/inout/live_rail/config.py:215`). A new UI must expose only capabilities actually admitted by configuration.
- Two kill-state writers target `logs/kill_switch_state.json`: the UAT switch stores loss accumulators/trip metadata; the risk gate writes a smaller record (`src/uat/kill_switch.py:176`, `src/core/ultron_risk_gate.py:208`). They cache state differently. The UAT loader replaces corrupt state with defaults; the risk loader returns false on errors (`src/uat/kill_switch.py:203`, `src/core/ultron_risk_gate.py:198`). A reliable operator halt requires a shared state authority and migration, not a direct UI file write.
- Implementation grounding returned GROUNDED for `Executor`, `LiveRailOrchestrator` and `KillSwitch`. This proves source/symbol presence, not runtime fitness. Memory/session logs were used as navigation only.

## 2. User experience

Keep saved-run review, research, replay and forward paper trading visibly distinct:

| Area | Proposed addition | What it tells the user |
|---|---|---|
| Research / Backtest results | Strategy vs Buy-and-hold comparison | Whether the strategy beat passive exposure over the same evaluated window, on a declared comparable basis |
| Runtime | Paper Trading workspace | New incoming prices, simulated orders, current positions and simulated account equity |
| Intelligence | Agent Tasks workspace, alongside existing event evidence | Which tools an agent proposes, which it ran, and the evidence produced |
| Header / Runtime | Persistent safety control: Halt new entries | Actual halt request, consumer acknowledgements, outstanding orders and existing exposure |

A saved run must not be required to open safety controls or inspect a current paper session. Changing the selected instrument must not silently change the scope of a global halt.

## 3. Enforced operator halt — first dependency

Proposed authority: one versioned safety-state service consumed by existing loss gates, the live hook, order submission and paper sessions. Extend/consolidate existing authorities rather than introduce another independent flag. Automatic loss reasons and operator halt reasons are separate latches; clearing one does not clear another. Preserve loss accumulators.

Proposed UI flow:

1. A persistent **Halt new entries** button sends an authenticated, origin-checked, idempotent operator command. It needs no multi-step confirmation before halting; an optional reason may be added afterwards.
2. Show **Halt requested** immediately. Show **Enforced** only when the safety state is durable and every relevant registered execution consumer acknowledges its version. An unreachable consumer means **Halt unconfirmed**, with its identity displayed.
3. Block new order admission at the final submission boundary, including plans approved before the halt. Version/lock handling must make halt acknowledgement and final submission ordering deterministic. Cancel working entry orders where supported and report each result; cancellation failure is not success.
4. Continue protective exits and position management. A halt is not a promise to flatten positions or stop all research jobs. Display existing exposure and keep **Close positions** out of the initial scope; it needs a separate venue-aware specification.
5. **Resume entries** is separate, review-gated and refused while an automatic loss latch, invalid state, stale worker or unreconciled order remains. No timed auto-resume.

Proposed state: schema version, monotonic revision, halt reasons, operator identity, request ID, UTC request time, durability status and consumer acknowledgements. Persist atomically with synchronization across writers. Do not let legacy writers overwrite the new state schema. Missing/corrupt state or unavailable safety service blocks new entries while retaining exit handling. Restart recovery preserves the latch. A disconnected browser cannot clear it.

Proposed API family: read status; request halt; review/request resume. Status distinguishes command persistence from consumer enforcement. Mutation authorization is independent of the instrument selector and independent of agent chat. Agents cannot resume trading or bypass this control.

Acceptance design: trip during queued submission; trip after approval/before send; duplicate commands; concurrent automatic trip; unreachable worker; corrupt/read-only state; restart; failed cancellation; protective exits still running; one latch cannot clear another. No production trip is required to test these cases.

## 4. Comparable buy-and-hold results

Add a backend comparison artifact consumed by Executive, Backtest Lab and research results; do not derive financial metrics in JSX.

Comparison contract:

- Bind exact instrument, corpus hash, UTC evaluation boundaries after warmup, price basis, initial account capital, currency/FX, notional allocation, residual cash, fees, spread/slippage, carry and tax treatment. Record source and configuration fingerprints.
- Use the strategy's actual evaluated window, including a selected tail preset. Enter passive exposure at the first declared executable price in that window and liquidate at its end under a stated convention. Never use future prices to choose an entry.
- Default passive allocation follows the same initial account capital and applicable investment/notional cap, with residual cash retained. State the allocation prominently. An unrestricted market-return reference can be an optional separate series; do not label it as an equally constrained account result.
- Passive long exposure is a reference, not a strategy signal. Strategy-only entry filters and minimum-profit gates do not suppress the reference. Instrument/venue constraints and the reference's declared allocation still apply. For SHORT strategies label the benchmark as a long-market reference; do not silently convert buy-and-hold into short-and-hold. Any short reference needs its own borrowing/financing contract.
- Compare account equity and percentage return on matching capital, with both gross and net views where costs are complete. Never subtract buy-and-hold percent return from strategy R. If the strategy artifact has only trade R and lacks reproducible account equity, mark the cash comparison unavailable.
- Mark-to-market equity and net liquidation value are different views. Declare realization/tax timing and carry coverage; missing costs make the relevant net comparison unavailable/provisional, not zero-cost.

Display: aligned equity chart, strategy return, buy-and-hold return, difference in percentage points, maximum drawdown, exposure and cost completeness. Zero trades must still show the strategy's actual flat/cash path when reconstructible. Avoid an alpha/edge claim from one historical difference.

Proposed result contract: comparison ID, strategy run/execution ID, common basis, strategy/benchmark series, metrics, comparability status, missing evidence and caveats. A read-only comparison endpoint may compute a separately identified derived artifact; it must not rewrite historical results or fabricate missing run provenance.

Acceptance design: rising/falling/flat series; no trades; equal-price entry/exit; timezone day boundary; gaps; short strategy; notional cap; fees/tax/carry mismatch; missing equity; stale corpus hash; warmup/tail-window alignment. Register any new benchmark financial calculation through the repository's formula/metric lifecycle before implementation; the existing horizon-in-R helper is not a drop-in account benchmark.

## 5. Forward paper-trading sessions

Reuse the market-port factory, feeder, strategy/risk path, paper order manager and settlement handover. Add the missing session supervisor, market-driven simulated fills/exits and durable recovery.

First proposed profile: an explicitly reviewed, supported BTCUSDT M15 feed with PAPER as the only reachable order venue. A session has its own validated configuration snapshot; do not edit ACTIVE_VERSION to start it. A feed/configuration/instrument that fails preflight stays unavailable with a concrete reason.

Flow: **Choose feed and strategy → Review simulated capital/account rules → Check readiness → Start paper session → Monitor → Stop new entries / manage existing simulated exposure**. Default view lists current sessions without a saved-run selector.

Session states: CREATED, PREFLIGHT, WARMING_UP, RUNNING, HALTED, STOPPING, STOPPED, ERROR. Session state, transport heartbeat, last market timestamp and safety state are separate facts. A live network feed must be labelled separately from historical stream playback.

Execution contract:

- Use only closed, causally available bars for strategy decisions. Fill at a declared subsequent executable quote/bar event, with measured or explicitly simulated spread, fees, latency and slippage. Never fill a close-generated signal earlier in its own bar.
- Add one simulation-pricing authority for entries and exits, handing identified outcomes into existing settlement. Reuse canonical SL/TP ordering and configured account policy; current full-position TP2 behavior remains explicit. Do not accept arbitrary UI-supplied profit as a simulated market exit.
- Use stable session/order/execution IDs and an append-only journal. Reconcile balances, positions, pending entries and settlements after restart before new admissions. Existing in-memory idempotency is insufficient for this session contract.
- Stale/disconnected/out-of-order market data stops new entries. Define warmup, deduplication, gap recovery and provider clock rules. Display unresolved valuation/exits during a feed outage; do not invent fills.
- Paper credentials and the paper order factory cannot route to a funded venue. Global safety halt applies to new entries; protective simulated exits continue.

Display feed freshness, warmup progress, simulated balance/equity, open positions, pending entries, fills, costs, rejections and safety acknowledgements. Stop behavior is explicit: stop entries and continue management, or request simulated liquidation and await settlement before final stop. Neither silently abandons exposure.

Acceptance design: controlled streaming ticks through bar/strategy/risk/fill/exit/ledger; latency/slippage; simultaneous stop/target; duplicates; restart during fill/settlement; feed loss; safety halt races; proof no funded-venue executor is reachable. These are proposed tests, not tests executed for this design review.

## 6. Dashboard agent tasks through existing tools

Wrap existing plan compilation, tool registry, executor and audit with a non-interactive session/task service. The current CLI confirmation path uses terminal input (`src/agent/agent_core.py:177`); a background CLI subprocess alone cannot implement a browser approval flow.

Initial tasks: inspect a run, explain rejections, prepare a research experiment, and monitor a paper session. Reuse registered deterministic plans and goal loops. New tools must be registered explicitly; the model cannot submit arbitrary code, shell commands, paths or unregistered tool names.

UI lifecycle: **Request → Show plan and scope → Execute allowed reads → Request approval for a concrete write → Execute → Show per-tool evidence/results**. States distinguish queued, running, awaiting approval, succeeded, partially failed, failed and cancelled.

Each task records task/session IDs, frozen scope/config/data fingerprints, registry version, ordered tool calls, validated arguments, approvals, timings, results and artifacts. Long work uses existing jobs with status/cancellation. Results labelled successful only after tool completion; partial or refused outcomes remain visible. Cancellation cannot claim a side effect was undone.

Proposed APIs: create task/preview, read state/events, approve a specific pending tool action, cancel. Approval binds the exact action/arguments/snapshot and is consumed once. Refreshing a tab must not rerun a write. Apply server-side permissions, path guards, bounded iterations/time and audit redaction; never rely on chat text as authorization.

The initial agent workspace cannot send funded orders, change account restrictions, promote models, or resume a halt. A later paper-start tool would require the same reviewed session preflight and user approval as the manual control. The model remains outside deterministic per-bar execution and final risk authority.

Acceptance design: a read task produces actual tool traces; unknown tool/path refused; scope change invalidates approval; duplicate submission cannot duplicate work; failed tool cannot produce an invented success; cancellation, restart and job reconciliation; no cross-session approval reuse.

## 7. Delivery order and decisions

1. Shared safety authority, state migration and final-submission enforcement, then the halt/resume UI.
2. Comparable passive benchmark artifact and result views; independent of the paper session rollout.
3. Forward paper supervisor, simulation pricing and durable accounting, then session UI.
4. Browser agent task bridge and tool traces; paper-start tooling only after paper sessions pass their own gates.

Recommended defaults: global halt scope initially; explicit resume review; passive allocation constrained by the declared capital/notional budget; BTCUSDT M15 as the first proposed paper profile; read-oriented agent tasks first. These are design proposals, not activated settings.

Before implementation, settle the passive allocation/tax convention, paper fill/exit model, feed recovery policy, operator authorization model and audited migration of the two existing kill-state writers. Missing provider capabilities or unmeasured economics must remain explicit blockers rather than guessed values.

No implementation is authorized by this document itself. Future changes need their own impact manifests and relevant execution, formula, runtime and safety checks.

## 8. Original design-review validation

Primary sources were inspected; no operational certification was attempted. Documentation completion check: 16 passed, 1 failed. The reproduced failure is an existing citation in `docs/architecture/entry-exit-map.md:26` pointing to server `do_POST` at line 2087, while the function is now at line 2184. The global gate also rejects unrelated shared-worktree code/config changes under a documentation-only manifest. No unrelated repairs were made, and repository-wide completion is not claimed.
