<!-- ============================================================= -->
<!-- ARCHITECTURE MIGRATION DOCTRINE — keep this block at the top.  -->
<!-- Canonical companion docs live in docs/architecture/.          -->
<!-- ============================================================= -->

# ARCHITECTURE MIGRATION DOCTRINE

> **This file is the permanent record of every session decision since April 2026.**
> Every entry below carries a date and a decision summary in timestamped order, so you can scroll back through the full history without replaying old conversations.
> Governed by [`CLAUDE.md`](CLAUDE.md) §6 (Persistent Logging Mandate).
> Cross-reference: [`CLAUDE.md`](CLAUDE.md) §2 for the companion docs map.
---

**North star — LLM context economy.** We migrate toward an event-driven LLM-event-
microservices architecture so a future LLM loads only the *one* service it needs
(ins → flow → outs) instead of the whole codebase. Microservice boundaries = context
separation. Telemetry is curated into per-episode "LLM logs" so context does not grow
unbounded. Every application flow is documented as a loadable context unit.

**Priority order (ranks above refactor speed):**
replay correctness > explainability > telemetry continuity > advisory-AI >
(structure validity ≠ execution validity).

**The five governance questions — apply as a pre-merge checklist to every change:**
1. Does replay remain deterministic?
2. Does telemetry remain comparable across runs?
3. Can this state be audited later?
4. Can an LLM reason about this event?
5. Is execution authority still isolated?

**Standing rules:**
- **Consolidate on `src/events/event_fabric.py` — never fork the event system.**
- LLMs are advisory governance, **never** execution authority.
- No lookahead in replay; deterministic seeds mandatory; comparison ignores
  `event_id`/`generation`/wall-clock `timestamp`.
- New telemetry is additive; no field removed without a documented superseding field.

**Migration sequencing index** (detail in `docs/implementation_plan/`):
- **M0** — Map & doctrine: `docs/architecture/{CODEBASE_STATE_MAP,EVENT_TAXONOMY,
  SERVICE_BOUNDARY_MAP,REPLAY_GOVERNANCE,LLM_GOVERNANCE_LAYER}.md` + `services/`.
- **M1** — Telemetry normalization (envelope trade writers) + per-episode LLM log.
- **M2** — Event extraction (CRTState transitions + silent EventTypes).
- **M3** — Orchestration de-coupling (kill `live_engine_hook` singletons).
- **M4** — Dependency inversion (governance/analytics stop importing `runtime.backtest_v2`).
- **M5** — LLM-layer hardening (`GOVERNANCE_MODE`, decision-path assertions, advisory event contract).

<!-- ============================================================= -->
<!-- SESSION LOG (newest first). Append new entries below the       -->
<!-- doctrine block, above prior entries.                           -->
<!-- ============================================================= -->

**CURRENT_TASK:** Raised whole-repo Jira file-coverage from 17.5% to 50.7% (exact-match methodology) via data-quality fixes, not new stories; added a pyan/graph.dot cross-check lens.
**NEXT_10_STEPS:** 1) user reviews the 2,165-row residual gap TSV 2) decide whether to file stories for `tools/`(3.6%)/`mt5_analytics/`(6.2%)/`grok/`lowercase(0%) 3) STORY-48.1 v7 rename-list recovery 4) REM-COST-04 commit decision 5) capture_tv.py commit-vs-revert decision 6) start any STORY-19/25/44/49-55 work 7) consider wiring the 387 pyan-uncovered `src/research/`-heavy modules into stories 8) decide on root-scratch-file cleanup (epic 11 adjacent) 9) regenerate `context/*.md` (STORY-19.10, still awaiting the user's prompts) 10) stage/commit `context/` reclassification.
**CONTEXT_DELTA:** `multi_llm/build_queue.jsonl` files-only edits across 258 stories (428 total, 0 dup ids); `DOC_TRACKING_INDEX.xlsx` +1 sheet (`Repo_Coverage_PyanWired`), `Story_Detail` +21 rows, `Master_Index.Story_IDs` filled for 1,159 docs; `grok/Book_PDF_File_Coverage_Grok.xlsx` Story_IDs refreshed for 503 rows. Nothing under `src/`/`configs/`/`tests/` touched.
**FOR_NEXT_MODEL:** Coverage methodology is now file-level-only by explicit user decision -- do not reintroduce folder-prefix credit without asking again.
**PROMPT_FOR_NEXT_MODEL:** n/a -- Claude-only turn, no handoff to another model this cycle.
**CONFIRMATION:** Was this produced by the intended role (Claude=Executor)? yes.
<!-- 1,612 NUL bytes removed here 2026-10-29 (ESE-X1). They were already present when the file was first committed (af2bda3d, 2026-10-14), between two complete entries; the text they replaced is not in git. Pre-fix copy: logs/archive/assistant_project_pre_nul_fix_20261029.zip (sha256 c81b54145c8ae781). -->
﻿<!-- ============================================================= -->
<!-- ARCHITECTURE MIGRATION DOCTRINE — keep this block at the top.  -->
<!-- Canonical companion docs live in docs/architecture/.          -->
<!-- ============================================================= -->

# ARCHITECTURE MIGRATION DOCTRINE

> **This file is the permanent record of every session decision since April 2026.**
> Every entry below carries a date and a decision summary in timestamped order, so you can scroll back through the full history without replaying old conversations.
> Governed by [`CLAUDE.md`](CLAUDE.md) §6 (Persistent Logging Mandate).
> Cross-reference: [`CLAUDE.md`](CLAUDE.md) §2 for the companion docs map.
---

**North star — LLM context economy.** We migrate toward an event-driven LLM-event-
microservices architecture so a future LLM loads only the *one* service it needs
(ins → flow → outs) instead of the whole codebase. Microservice boundaries = context
separation. Telemetry is curated into per-episode "LLM logs" so context does not grow
unbounded. Every application flow is documented as a loadable context unit.

**Priority order (ranks above refactor speed):**
replay correctness > explainability > telemetry continuity > advisory-AI >
(structure validity ≠ execution validity).

**The five governance questions — apply as a pre-merge checklist to every change:**
1. Does replay remain deterministic?
2. Does telemetry remain comparable across runs?
3. Can this state be audited later?
4. Can an LLM reason about this event?
5. Is execution authority still isolated?

**Standing rules:**
- **Consolidate on `src/events/event_fabric.py` — never fork the event system.**
- LLMs are advisory governance, **never** execution authority.
- No lookahead in replay; deterministic seeds mandatory; comparison ignores
  `event_id`/`generation`/wall-clock `timestamp`.
- New telemetry is additive; no field removed without a documented superseding field.

**Migration sequencing index** (detail in `docs/implementation_plan/`):
- **M0** — Map & doctrine: `docs/architecture/{CODEBASE_STATE_MAP,EVENT_TAXONOMY,
  SERVICE_BOUNDARY_MAP,REPLAY_GOVERNANCE,LLM_GOVERNANCE_LAYER}.md` + `services/`.
- **M1** — Telemetry normalization (envelope trade writers) + per-episode LLM log.
- **M2** — Event extraction (CRTState transitions + silent EventTypes).
- **M3** — Orchestration de-coupling (kill `live_engine_hook` singletons).
- **M4** — Dependency inversion (governance/analytics stop importing `runtime.backtest_v2`).
- **M5** — LLM-layer hardening (`GOVERNANCE_MODE`, decision-path assertions, advisory event contract).

<!-- ============================================================= -->
<!-- SESSION LOG (newest first). Append new entries below the       -->
<!-- doctrine block, above prior entries.                           -->
<!-- ============================================================= -->

**CURRENT_TASK:** Raised whole-repo Jira file-coverage from 17.5% to 50.7% (exact-match methodology) via data-quality fixes, not new stories; added a pyan/graph.dot cross-check lens.
**NEXT_10_STEPS:** 1) user reviews the 2,165-row residual gap TSV 2) decide whether to file stories for `tools/`(3.6%)/`mt5_analytics/`(6.2%)/`grok/`lowercase(0%) 3) STORY-48.1 v7 rename-list recovery 4) REM-COST-04 commit decision 5) capture_tv.py commit-vs-revert decision 6) start any STORY-19/25/44/49-55 work 7) consider wiring the 387 pyan-uncovered `src/research/`-heavy modules into stories 8) decide on root-scratch-file cleanup (epic 11 adjacent) 9) regenerate `context/*.md` (STORY-19.10, still awaiting the user's prompts) 10) stage/commit `context/` reclassification.
**CONTEXT_DELTA:** `multi_llm/build_queue.jsonl` files-only edits across 258 stories (428 total, 0 dup ids); `DOC_TRACKING_INDEX.xlsx` +1 sheet (`Repo_Coverage_PyanWired`), `Story_Detail` +21 rows, `Master_Index.Story_IDs` filled for 1,159 docs; `grok/Book_PDF_File_Coverage_Grok.xlsx` Story_IDs refreshed for 503 rows. Nothing under `src/`/`configs/`/`tests/` touched.
**FOR_NEXT_MODEL:** Coverage methodology is now file-level-only by explicit user decision -- do not reintroduce folder-prefix credit without asking again.
**PROMPT_FOR_NEXT_MODEL:** n/a -- Claude-only turn, no handoff to another model this cycle.
**CONFIRMATION:** Was this produced by the intended role (Claude=Executor)? yes.

==== 📝 SESSION LOG ENTRY
Date: 2026-10-10
Topic: Research Navigator — register the Phase-1 read-only reconciler (commit 2, lane/research-navigator)
Decision/Output: Registered scripts/governance/nav_reconcile.py as SCR-499 in docs/governance/script_registry_stubs.jsonl with a real classified purpose (DESCRIPTIVE/DATA read-only indexer; purpose != GRANDFATHER_UNCLASSIFIED) plus a matching seed overlay in scripts/governance/seed_script_registry.py, and additively pinned nav_reconcile.py in script_registry_grandfather.json (498 -> 499) so stubs==pin==499. This closed the latent test_grandfather_paths_match_stubs bug (adding a stub without a matching pin add would have failed pin==stubs). Regenerated docs/reference/script-matrix.md via the matrix generator. The indexer is read-only: it reads the four declared source workbooks (DOC_TRACKING_INDEX.xlsx, RESEARCH_SCRIPTS_INTENT_TRACKER.csv, scripts_business_functionality.xlsx, Infrastructure Inventory.xlsx), mutates no source/config/registry, executes no other script, and makes no economic/G001 claim. It emits a DERIVED index under data/nav_index/ (gitignored, not a governed surface): artifacts.jsonl (1918), relationships.jsonl (57), reconciliation.json. Identity rule enforced per spec §9/§10: records join ONLY on equal normalized full POSIX path; the 10 basename-only scripts_business_functionality rows are surfaced as inferred_candidates, never verified-joined. Manifests: CH-research-navigator-reconcile-v1.impact.json (IMPACT: APPROVED) + .completion.json (COMPLETION: COMPLETE). Full SITS registry floor GREEN (test_script_registry.py 49 passed).
Belief Update / ROI / Goal:
  Goal: ship the Navigator as a non-authoritative derived navigation surface over existing sources, never a second research architecture.
  Belief: a governance CLI may legitimately keep logic_in_script (precedent SCR-179 construction_protocol.py); missing_impl is a visibility backlog, not a CI fail. The pin==stubs invariant must be maintained additively per new script or the registry floor reddens.
  Knowledge ROI: high — proves a read-only metadata indexer can be registered and certified on this anchor without executing or mutating any source.
  Action: commit 2 lands the reconciler + its registration; commit 1 (3b5af83) already landed the pre-existing-drift repair.
Open Questions: none. Deferred to Phase 2: add a search/filter static HTML surface over data/nav_index/ and wire the SSOT overlap-map reference (read-only, separately manifested).
Next Step: git add + commit (hooks run the governed floor; pre-commit GREEN_FLOOR is green). No --no-verify needed unless a pre-existing unrelated red appears.
---
## 2026-10-15 21:09 — FM semantic names from fm_id_values.html

S1 follow-up validation: saved per-strategy audit now retains observation ts and reason. Final affected suites: 91 passed, 2 session-log failures; the historical prefix independently contains the 318-entry overflow and four malformed entries above. Existing citation failure also remains open. Construction execution attempts interrupted; required ownership/census scans are not claimed complete.

S1 validation correction: the earlier raw-byte prefix count of 33 ignored CRLF marker lines. Universal-newline verification confirms 318 pre-existing entries and missing Open Questions at 65/67/73/75. No concurrent log rotation is inferred. Final session-log rerun: 3 passed, 2 same historical failures (319 entries including this session).

S3 construction follow-up: validate-completion executed the required targets, 65 passed and 3 failed in 201.44 seconds, including census freshness/adjudication failures. Undeclared shared-checkout governed changes also block completion. Validation state d23701efbcc2+769ffe0a6feb; only status docs/log and the untracked completion record updated afterwards. Scoped 95-test pass remains valid; no global or semantic certification claimed.

S2 construction follow-up: required validation executed, 65 passed and 3 failed in 210.98 seconds, including census freshness/adjudication failures. Undeclared shared-checkout governed changes also block completion. Check state d23701efbcc2+fd4b55357a52; subsequent changes are status-only docs/log and completion record. Scoped 136-test pass remains valid; no global/full semantic certification claimed.

S4 construction follow-up: required checks executed, 65 passed and 3 failed in 266.66s, including census freshness/adjudication failures. Undeclared shared governed surfaces also block completion. Check state d23701efbcc2+99fad442a0a0; subsequent changes are status-only docs/log and completion record. Scoped 147 tests and 160 synthetic parity observations remain valid; no global/full semantic certification.

S5 construction follow-up: required checks executed, 65 passed and 3 failed in 179.60s, including census freshness/adjudication failures. Undeclared shared governed changes also block completion. Check state d23701efbcc2+aeecba1b5dee; subsequent changes are status-only docs/log and completion record. Scoped 183-test pass remains valid; no global or full semantic certification.

S6 construction follow-up: required checks executed, 65 passed and 3 failed in 241.14s, including census freshness/adjudication failures. Undeclared shared governed changes also block completion. Check state d23701efbcc2+8d449c694ca9; subsequent changes are status-only docs/log and completion record. Scoped 253-test pass remains valid; no global/full semantic certification.

S7 validation follow-up (2026-10-29): 244 focused tests passed. Documentation/findings/topic checks 16 passed and 1 failed on the previously identified three stale citations. Scoped syntax/whitespace, HTML unique section/evidence links and review index passed. Required construction validation executed: 65 passed, 3 failed, 4 warnings in 416.06s, including census freshness/adjudication failures; undeclared shared governed changes also block completion. Check state d23701efbcc2+c3ad26ff5961. Later changes are status-only docs/log with final binding in completion manifest. S7 scoped correction delivered; score/BOS business intent and full certification remain open. Next review: S8.

S8 validation follow-up (2026-10-29): Final focused evidence/caller/observer/BitNet suites 310 passed. Synthetic two-instrument comparison against pre-edit S8 under identical current helpers and controlled sizing/model calls: 486 decisions and numeric geometry matched excluding intended timestamp/reason/score_evidence fields. Pre-edit source SHA256 e69655da997a0fa755a0ea2dc179939044cf446c843005ee83c64ac2e67016c1. Documentation/findings/topic checks 16 passed/1 failure on three previously identified stale citations; scoped syntax/whitespace, HTML section/links and review index passed. Required construction checks executed: 65 passed, 3 failed, 4 warnings in 811.79s, including census freshness/adjudication; undeclared shared governed changes also block completion. Check state d23701efbcc2+15ae10379645. Later edits are status-only docs/log and final binding is in completion manifest. Scoped correction delivered; SB-07, model training semantics and full certification remain open. Next review: S9.

---
📝 SESSION LOG ENTRY
Date: 2026-12-22T18:08Z
Topic: Preregistered forward test of ASIAN-CONT-XAUUSD-M30-V1, judged only by the lower confidence bound of mean R
Decision/Output: Owner's five points (freeze, forward sample, multiple testing, sequential looks, lower bound of mean R above 0). CH-asian-continuation-forward-prereg-20261222: docs/research/asian-continuation-xauusd-v1-forward/ (PREREGISTRATION.md, test.json, freeze.json) and src/research/asian_continuation_forward_test.py. The paper runner refuses to start if the rule, code, costs, config or terms changed, or if shared code changes the rule's trades on a fixed made-up series. summary.json shows counts between looks and a mean only at a look. Tests: tests/research/test_asian_continuation_forward_test.py (11).
Belief Update / ROI / Goal: Goal: account D. Belief: backtest profit and pass chance are not evidence for a rule picked from 3,854; one frozen rule on new trades is one test with a four-look correction. Simulated false pass 4.3%, power 81% at +0.239 R, 35% at half. Knowledge ROI: high, slow (about 38 months to the last look). Action: no tuning and no early verdict.
Open Questions: Two forward tests at 5% each (with E-CRT-SWEEP-XAUUSD-V1) give about 10% chance of at least one false pass.
Next Step: Owner reviews the PR and starts the run on the trading PC.
---
📝 SESSION LOG ENTRY
Date: 2026-12-22T17:50Z
Topic: Live-candle paper run for the Asian-hours continuation rule (MT5 feed, 45 USD risk, off by default)
Decision/Output: CH-asian-continuation-live-paper-20261222, on top of the merged MT5 candle feed (#18). src/research/asian_continuation_paper.py reads MT5CandlePort bars, applies the frozen rule and appends OPEN/CLOSE events to <out>/events.jsonl plus summary.json. Only entries recorded within 60 s of the signal candle's close count as forward. Restarting with the same --out rebuilds an open trade from 2,000 candles of history and writes nothing twice. MT5CandlePort.quote() (read-only symbol_info) records the broker's real bid and ask at each live entry and exit. No order manager, executor or kill-switch dependency; ACTIVE_VERSION unchanged. Replay of 16,000 real gold candles through a stand-in terminal: 65 of 65 reference trades from 2026-03-20, 4 of them too wide to size at 45 USD. Tests: tests/research/test_asian_continuation_paper.py (6).
Belief Update / ROI / Goal: Goal: account D. Belief: realistic fills keep +0.239 R of +0.263 R, but the search that found the rule made +0.002 R in a walk-forward, so only new candles can settle it. Knowledge ROI: high, slow (about 7 trades a month). Action: run it forward unchanged.
Open Questions: Not yet run on a real MT5 terminal; ICMarkets demo prices are not FundedNext prices.
Next Step: Owner reviews the PR and starts the run on the trading PC.
---
📝 SESSION LOG ENTRY
Date: 2026-12-22T17:10Z
Topic: Asian-hours continuation rule for gold added as a paper-only strategy, off by default
Decision/Output: CH-asian-continuation-paper-20261222. src/research/asian_continuation.py streams M15 candles and applies the frozen 30-minute rule in docs/research/asian-continuation-xauusd-v1/ (hash-pinned spec, 293 reference trades). Reuses RangeDetector.compute_atr, ParentCandleBuilder D1, walk_prices, ComponentCostModel and rollover_weekdays. XAUUSD M15 2023-05-01..2026-11-20 (84,390 candles): 292 closed trades and 1 open at the end of the file, 0 differences from the study. No config, live rail or control-plane change; ACTIVE_VERSION unchanged. Tests: tests/research/test_asian_continuation.py (15). Status page: HtmlArtifacts/asian_continuation_paper_20261222.html.
Belief Update / ROI / Goal: Goal: account D. Belief: +0.263 R after costs (t 3.18) is the best of 3,854 rules tried on this same file, luck p 0.66, so it is a lead and not an edge. Knowledge ROI: medium. Action: keep the rule frozen; only candles it was not found on can test it.
Open Questions: Does the owner want it on a live paper feed (needs the MT5 paper feed of PR 18)?
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-22T11:05Z
Topic: Live MT5 candle feed for the paper runner (read-only) and the broker-time fix in its replay
Decision/Output: DataVenue.MT5_CANDLES now builds MT5CandlePort (src/inout/live_rail/mt5_candle_port.py): closed M15 candles polled from a running terminal through ReadOnlyTerminal, which keeps only seven read/connect calls (no order_send). Server clock converted once through the configured clock; refuses another broker server, future candles, missing candles and repeated read failures. LiveRailOrchestrator.run_candles tags each audit record phase=history|live and refuses to start with an uninitialised or tripped kill switch. CLI: run_live_rail.py --paper --arm mt5 with configs/experimental/spec/live_rail_mt5_paper_run.json. Replay arms (bars/ticks) now convert the corpus through its reviewed clock record instead of labeling broker time UTC. Tests: tests/test_live_rail_mt5_candles.py (17).
Belief Update / ROI / Goal: Goal: forward paper evidence for account D. Belief: the paper rail equals the backtest on the same candles (8/8 trades, 2026 windows); before the clock fix the replay command took 0 of 4 trades in three windows because its times were 3 hours late. Knowledge ROI: high once it runs on the PC. Action: owner runs it; about 9 trades a year are expected, so evidence accrues slowly.
Open Questions: Does the PC have models/zone_registry_v4_2026_07.json (gitignored; without it the run halts on its first candle)? Is its terminal on ICMarketsSC-Demo?
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-22T09:10Z
Topic: Live feeder marks native MT5 candle volume as MT5 tick count, so the live planner can score it
Decision/Output: LiveRailFeeder now sets volume_basis=MT5_BAR_TICK_COUNT and source_binding_verified on its frame only when every bar in the window has venue MT5_CANDLES and was not summed from ticks (n_ticks == 0). Before this nothing in src/ set those attributes, so GateIntelligence answered INCOMPLETE_INPUT to every live plan. TickDB, Binance, LongPort, tick-summed and mixed windows stay refused. GateIntelligence and FeaturePipeline are unchanged. Tests: tests/test_live_rail_feeder.py (6 new, feeder output through ExecutionPlannerV1_2).
Belief Update / ROI / Goal: Goal: account D needs a live path that can place a trade. Belief: the planner refused 32/32 baseline trades on this check alone or with an unsupported intent; with the check satisfied it approves 4/32, so the backtest does not describe what the live planner would trade. No effect today: MT5_CANDLES still builds no port (F-099 update 2026-10-04). Knowledge ROI: medium. Action: decide on an MT5 candle source before relying on the live planner.
Open Questions: Who builds the MT5 candle source for the live rail; should the backtest apply the live planner's score?
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-22T05:30Z
Topic: Human review step for tradehlt_research hypotheses (hold-out check, admit/reject log) and optional Ollama backend
Decision/Output: Owner chose to extend the existing tradehlt_research package (feature/local-research-agent, rebased onto semanticos_impl) instead of the pasted "connected design" layout, with the defaults stated in the project thread. CH local-research-hypothesis-review: tradehlt_research/review.py adds holdout-check (operator receipt with role holdout, no shared trade IDs, frozen comparison re-measured, label-shuffled zero-edge p-value; settings in review_policy.json), review (admit only after a passed hold-out check; one decision per plan) and review-log (append-only hash-chained results/local_research/hypothesis_admissions.jsonl). model.py adds a loopback Ollama /api/chat backend using llama_gate sampling; BitNet stays default. Ragas/DeepEval remain report-only; the monitor stays read-only. Tests: tradehlt_research/test_review.py (10); package suite 104 pass, 6 skipped (ragas, deepeval, sentence-transformers absent).
Belief Update / ROI / Goal: Goal: research ideas reach a person with evidence that they repeat out of sample. Belief: with about 32 engine trades in 3.5 years most hypotheses will fail the hold-out check; that is the intended outcome. Knowledge ROI: medium. Action: run the agent on account_backtest discovery reports and hold out 2025-07..2026-11.
Open Questions: Which hold-out file the owner will approve; whether admitted hypotheses should feed the pre-registration list automatically.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T19:40Z
Topic: Fix 1 of the missed-trades plan: optional reset when price closes through the sweep wick (off by default)
Decision/Output: Owner said "continue" to building fix 1. CH-sweep-close-through-reset-20261221: backtest.sweep_close_through_reset (optional bool, absent = false). New constructor rule CR-SWEEP-CLOSE-THROUGH (priority 30, after sweep-age expiry), handler sweep_close_through, op op.sweep.closed_through (strict: SHORT close > sweep price, LONG close < sweep price), terminal reason SWEEP_CLOSE_THROUGH (terminal_reason_map.yaml). CRTBarDriver sets engine._sweep_close_through_reset. Resolver path untouched. No config declares the key; ACTIVE_VERSION unchanged. Tests: tests/config_layer/test_sweep_close_through.py (11); policy rule count 14 -> 15. Re-pinned decision-chain file hashes and source-surface AST hashes for touched files (validator clean on Python 3.12). active_models.yaml citation 486 -> 531.
Belief Update / ROI / Goal: Goal: account D / find missed trades. Belief: on XAUUSD M15 2023-05..2026-11 the switch replaces 22 of 32 trades; 30 trades +5.31R vs +2.67R; development 2023-05..2025-06 -0.34R -> +0.01R (n 21 -> 20); hold-out 2025-07..2026-11 +0.89R -> +0.51R (n 11 -> 10). Fails the pre-set hold-out bar (worse than active, n < 30). Account D 7/23 vs twin 1/23 (active 3/24 vs 3/24). Adding the extension reset after an H4 flip (fix 2) is worse: 35 trades +2.95R, hold-out +0.17R. Knowledge ROI: medium. Action: keep the switch off; the engine trades ~9 times a year, so no single fix can be judged on 17 months of one instrument.
Open Questions: Can a fix be judged at all with ~10 hold-out trades? More instruments, or forward data after 2026-11-20?
Next Step: Owner review of the PR; fix 3 (session check before the setup is spent) next per the plan.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T18:40Z
Topic: Control plane switched to FastAPI + uvicorn (route logic unchanged, stdlib fallback)
Decision/Output: Owner: "Switching the control panel to FastAPI". CH-control-plane-fastapi-20261221: src/control_plane/asgi_app.py replays each request into server.create_handler over an in-memory connection (one route table, identical answers); ROUTES declares every handler route as a FastAPI path operation (/docs, /openapi.json; drift test); request_guard runs as middleware so /docs is guarded too. ControlPlaneServer(backend=fastapi|stdlib), default fastapi when installed; loopback-only host check fixes FRC-190 (strict xfail removed). Extra tradelatest[control_plane]. Docs updated (architecture.md, conventions.md, architecture-memory.md, topics/context-report.md). Tests: tests/control_plane/test_asgi_app.py (26: parity stdlib vs fastapi, drift, guard, loopback).
Belief Update / ROI / Goal: Goal: a standard server with docs and middleware, without changing what any route does. Belief: TradeHlt's request_guard already gave the Host/Origin protection FastAPI was expected to add; the gain is uvicorn, /docs, middleware, and a safe path to native routes. Knowledge ROI: low (infrastructure). Action: port routes natively only area by area, guarded by the parity tests.
Open Questions: Port routes to native FastAPI handlers? Token for mutating routes?
Next Step: Owner runs scripts/control_plane/run_server.py on the PC after pip install tradelatest[control_plane] and checks /docs.
Date: 2026-12-22T07:30Z
Topic: Preregistered E-CRT-SWEEP-XAUUSD-V1 (textbook H4 CRT setups taken only while the engine is in SWEEP)
Decision/Output: Owner asked to pursue Account D and approved the forward test of the strongest lead. Re-ran the engine trace on the full XAUUSD M15 file (84,390 bars, faec9cfb, active v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11; 32 trades +2.67 R, matches 2026-12-21). Reproduced the post-hoc split (93 trades +0.45 R, t 2.00; halves +0.43 / +0.47). Rule with the filter applied before trade management: 97 trades +0.41 R net (t 1.89); unfiltered 284 setups -0.03 R. Account D firm_legal in-sample 60/66 starts vs twin 42/66. Frozen package docs/research/crt-sweep-xauusd-v1/ (spec, rule + trace scripts, development result, freeze hashes, LF in .gitattributes) and preregistered_experiments.md entry. Forward from 2026-11-21; futility at 20 trades; decision at 40 trades or 2027-12-31.
Belief Update / ROI / Goal: Goal: a forward-tested edge of at least +0.1 R for Account D. Belief: the SWEEP split is the only lead with t near 2 and consistent across halves, but it was found on this history. Knowledge ROI: high if forward data confirms; about 27 trades a year means a slow answer. Action: log forward trades each month from the PC export; no tuning.
Open Questions: Who exports the monthly MT5 file; whether to test the same rule on other symbols (new experiment id).
Next Step: Owner review of the PR; first forward update when data after 2026-11-20 arrives.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T18:05Z
Topic: Checked LLM output for the offline llm_research pipeline (no eval, strict policy schema, one retry, recheck on trades)
Decision/Output: Owner said "continue" after the framework mapping (item 1). CH-llm-research-checked-output-20261221: new src/llm_research/safe_expr.py (comparisons joined by AND/OR, arithmetic over feature names; everything else refused) replaces eval() of LLM text in PolicyEngine; _parse_policy validates the whole object (keys, enums, factor in (1, factor_cap], weights, every condition naming a real CSV column), reports all errors, never truncates; _llm_extract retries once with the errors; verify_policy removes filters/boosters the trades contradict or never match and records the numbers in ExtractedPolicy.verification. Fixes review #52 (every LLM policy fell to the fallback on a TypeError) and #51 (forward test crashed on policy._source). llm_scorer (shared with the live llm_engine) untouched. Tests: tests/llm_research/test_policy_checks.py (23).
Belief Update / ROI / Goal: Goal: research LLM output that cannot run code or invent features. Belief: the LLM path had never produced a used policy (#52), so no past forward-test result reflects an LLM policy. Knowledge ROI: medium (two latent defects found). Action: wire a CLI only if the owner wants to run this pipeline.
Open Questions: Nothing calls extract_patterns/run_forward_test today; is this pipeline still wanted?
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T17:45Z
Topic: Optional MLflow copy of auto-tuner checkpoints so tuning runs can be compared
Decision/Output: Owner picked "MLflow for parameter searches ... an optional copy". CH-tuner-mlflow-mirror-20261221: src/utils/mlflow_mirror.py reads a checkpoint JSON (TunerResult list, multi or single shape) and writes parent run (keyed by checkpoint sha256; best params/score, trial_score curve) + one child per trial (params, score, flattened numeric metrics, per-instrument score/metrics; -999 trials FAILED without score). Same bytes twice = no-op; grown checkpoint = new parent; crash-left partial parent replaced. CLI scripts/training/mlflow_mirror_tuner.py (SCR-550), extra tradelatest[mlflow], default store sqlite results/mlflow/mlflow.db. Tests: tests/test_mlflow_mirror.py (8).
Belief Update / ROI / Goal: Goal: compare tuning sessions side by side. Belief: checkpoint JSON is the right source (live_log has no session id). The MLflow store is a disposable projection like parquet_store, so the no-database rule holds. Knowledge ROI: low (tooling). Action: mirror the PC's existing results/tuner checkpoints.
Open Questions: Should the tuners call the mirror automatically at each checkpoint (opt-in flag)?
Next Step: Owner runs the CLI on a real checkpoint and opens mlflow ui.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T17:30Z
Topic: corpus_store Parquet cache integrity (fixes ported back from the TradingEngine CandleStore review)
Decision/Output: Owner picked "the candle storage fixes". CH-corpus-store-cache-integrity-20261221: manifest 3.0 pins the Parquet payload (cache.size always, cache.sha256 under strict) so a replaced/truncated Parquet is STALE; Parquet + manifest written via temp file + os.replace (manifest last = commit point); timestamp column is timestamp[us, tz=UTC] on disk, still served as naive UTC Candle stamps; tz-aware read bounds converted to UTC; read() docstring now states the end-inclusive window the code and tests already used (DOC_DRIFT). AdmittedCorpus/load() untouched. Tests: tests/data_ingestion/test_corpus_store_cache_integrity.py (9, synthetic corpus, no real data needed).
Belief Update / ROI / Goal: Goal: trustworthy candle reads for research windows. Belief: the cache could serve a Parquet file it never vouched for; now it cannot. Knowledge ROI: low (mechanics). Action: rebuild existing caches once (ensure_fresh does it).
Open Questions: Spread is still dropped and reads load the whole table; neither was asked for.
Next Step: Owner review; on the PC run tests/test_corpus_store.py against the real corpus.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T16:00Z
Topic: PR 10 candidate tested on the full XAUUSD M15 file; 8 h EXPANSION TTL dropped (owner decision)
Decision/Output: Runs on XAUUSD M15 2023-05-01..2026-11-20 (84,390 bars), $90 risk, Account D replay (firm_legal, full-period starts) vs zero-edge twin. Active: 32 trades +0.083 R (3/24 vs twin 3/24). Fusion fix only: 40 trades +0.095 R (4/28 vs 4/28), all 32 active trades unchanged + 8 new (+1.14 R). Fusion + 8 h TTL: 39 trades -0.188 R (2/29 vs 4/29); TTL removed 13 late-retest trades worth +7.89 R. TTL + hours filter off: 83 trades -0.228 R (0/60 vs 19/60); Asia n11 -0.50 R, other hours n33 -0.19 R. Owner picked "Fusion fix only": candidate config now differs from active only by engine_runner.crt_sweep_evidence=crt_setup.
Belief Update / ROI / Goal: Goal: account D. Belief: the fusion fix recovers setups without harming existing trades; the 8 h TTL destroys late winners; the London/NY filter is supported (weakly). No variant has an edge (t < 2, Account D = twin). Knowledge ROI: high (stopped a harmful change). Action: keep fusion fix as candidate; do not promote on this evidence.
Open Questions: Is a longer TTL (24-48 h) neutral on real data while still clearing synthetic jams?
Next Step: Owner review of PR 10.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T10:50Z
Topic: Missed-trade fixes: fusion credits the confirmed CRT sweep; EXPANSION TTL so stuck setups stop blanking days (candidate config only)
Decision/Output: Owner: "FIX THESE". engine_runner.crt_sweep_evidence (execution_bar legacy default | crt_setup), backtest_v2 passes context crt_setup (sweep_detected, double_sweep, candles_since_sweep from the CRT sweep event). New candidate config v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_setupfix_2026_12 = active + crt_sweep_evidence=crt_setup + EXPANSION TTL 495 bars/124 h -> 32 bars/8 h. ACTIVE_VERSION unchanged. Tests: tests/test_engine_runner_crt_sweep_evidence.py. Citation lines updated (entry-exit-map.md, scoring-engines.md). Manifest CH-crt-setup-sweep-and-expansion-ttl-20261221.
Belief Update / ROI / Goal: Goal: account D. Belief: on a synthetic 4-week tape of 20 designed setups the candidate takes 5 trades vs 3, refuses 0 vs 3, and no day is blanked (4 expansions expire); account D phase 1 passes (was $4.49 short). On real XAUUSD 2026-10-30..11-20 it reaches 3 retests vs 0 but all are off-session, so 0 trades either way. More trades is not more edge. Knowledge ROI: medium. Action: measure the candidate on the 2-year corpus against the zero-edge twin before any promotion.
Open Questions: Is 8 h the right TTL? Should live_engine_hook also pass crt_setup?
Next Step: 2-year corpus run on the PC, old vs candidate vs zero-edge twin.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T08:10Z
Topic: Close remaining security and promotion findings from the 2026-11-30 src code review
Decision/Output: Re-checked against fc569a05: CORS (#21), /ui_kits traversal (#22) and partial-instrument re-validation (#41) were already fixed (CH-20261130-*). Fixed now (CH-20261221-control-plane-security-promotion): /files glob refuses '..', drive and absolute patterns and symlinks out of the repo (request_guard.glob_files); token/api_key/password/secret fields redacted from requests.log; instrument labels reduced to [A-Z0-9_-] (FRC-003); monitor_history and run-trace manifests contained (FRC-169, FRC-157); promote_v2.py passes csv_paths, compares PROMOTED and exits 1 on failure, and promote_from_report refuses the multi-strategy marker instead of writing it over every CRT param (#39); dashboard Gaussian promote goes through GaussianModelRegistry.promote_gaussian so __active__[instrument] moves and the quality guards apply (#15); _promote_registry leaves _meta alone (FRC-119); promotion.manager command forwards --data-dir/--instruments to from-report and requires --checkpoint/--report per subcommand (FRC-089, FRC-092); agent promotion tool resolves csv_paths from a required instruments arg (FRC-044). Seven strict xfails removed.
Belief Update / ROI / Goal: Goal: safe control plane and a working promotion path. Belief: the promotion path still fails closed on the stale promotion_base_version (by design, CH-20261130-promotion-stale-base). Knowledge ROI: low. Action: owner review.
Open Questions: Should multi-strategy reports ever reach configs/production? Mutating routes still rely on Host/Origin checks, not a token.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T06:00Z
Topic: Account D strategy review (second pass): lot-step floor fix and one_at_a_time ordering/refusal
Decision/Output: TradingEngine review tool (branch claude/project-thread-0dzk5z, 800323d) run on the owner PC against TradeHlt 60818af8: Gemini answered Q6-Q8 (quota then exhausted), 9 findings verified at source. CONFIRMED DEFECT: floor_to_lot_step floored exact grid multiples one step low (0.29 -> 0.28; 125 of 1,000 sizes 0.01..10.00), so mt5_demo rejected valid volumes and UltronRiskGate trimmed hints; fixed by rounding the quotient to 9 decimals before the floor. one_at_a_time now stable-sorts by entry_ts and raises on missing times (current callers sort; pool has no missing exits, so recorded results are unchanged). Not defects: sizing ignores stop cost (callers add it), stack_pooled key mismatch, Candidate missing @dataclass. Probes (400 worlds, firm_legal): paid 18% at 0 edge, 38% at +0.10R, 58% at +0.20R (CRT -0.019R); weekend holds 24 trades avg -0.42R (look-ahead in the skip test); FundedNext 0.0016% commission shifts about 0.005R; best stop band +0.16R/167 trades is within multiple-testing noise. Owner approved both fixes (decision card 2026-12-21). Manifest CH-lot-step-and-one-at-a-time-20261221 (APPROVED).
Belief Update / ROI / Goal: Goal: account D. Belief: the code bugs found do not explain CRT's missing edge; entry/stop/target logic (Q1-Q5) is not reviewed yet. Knowledge ROI: medium. Action: review Q1-Q5 after the Gemini quota resets.
Open Questions: Backtests sized through size_trade_lots may differ by one step on exact multiples; not re-run.
Next Step: Owner review of the PR; Gemini Q1-Q5 run.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T05:05Z
Topic: CORRECTION - firm_legal breach doubling was float error; limits now compared in cents
Decision/Output: Margin re-run (1,000 worlds, commit bec635ff): CRT firm_legal breach 0.264 -> 0.062, stuck 0.718 -> 0.919, paid 0.143 unchanged vs twin 0.161. Diagnosis on 400 worlds with no margin: 64 of 69 overall breaches over by < $0.000001; margin 1.000001 leaves 5. So the cause was a sized stop landing exactly on the floor, not loss overshoot. firm_legal (daily_limit_strict) now compares both limits in whole cents. Loss tail: CRT 530 losers, 4 > 1.0x budget, 1 > 1.25x (max 3.95x, Fri-Sun hold); RANDOM 698 losers, 3 > 1.25x (max 4.85x). Largest losses are weekend holds. Equation row C8d.6 corrected at source.
Belief Update / ROI / Goal: Goal: account D. Belief: CRT has no edge under any replay (paid below its zero-edge twin by 1-2 points); the replay is no longer the bottleneck. Knowledge ROI: medium. Action: stop tuning firm rules; next lead is the weekend-hold tail (exit or skip before the weekend), as a tail trim, not an edge.
Open Questions: Re-run with the cent comparison not yet done.
Next Step: Push to PR #8; re-run the firm_legal rows.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T04:45Z
Topic: firm_legal funnel re-run result and loss-overshoot margin in firm_legal sizing
Decision/Output: Funnel re-run on the owner PC (1,000 worlds, seed 7, ideas256_pool.parquet 2,916 rows, commit 386d7ca1, TradingEngine .venv 3.12.10): legacy CRT row reproduces the 2026-11-28 funnel (p1 0.455, funded 0.241, paid 0.127). CRT paid legacy 0.127 / firm_legal 0.143 / firm_legal+on_demand 0.104 vs zero-edge twin 0.139 / 0.154 / 0.119: no edge; the lift is the rules. CRT breaches 0.136 -> 0.264 under firm_legal (twin 0.136 -> 0.084). Owner 'add it': TrialPolicy.loss_overshoot_multiple (firm_legal 1.25, legacy 1.0); size-down policies size every trade to min(stop, daily room / k, floor room / k). Script docs/analysis/account_d_firm_legal_20261221/funnel_firm_legal.py added. Manifest CH-firm-trial-policy-margin-20261221. 75 firm/stack tests pass on 3.12.
Belief Update / ROI / Goal: Goal: know whether any candidate can pass account D and pay. Belief: CRT carries no edge on account D under either replay; net $ per account is positive even at zero edge because loss is capped at the fee, so it is not evidence. Knowledge ROI: high (closes the "replay was the problem" question). Action: re-run firm_legal rows with the margin; then look for edge, not rules.
Open Questions: 1.25 ASSUMED until the pool's loss tail is measured. Training windows only, in-sample.
Next Step: Owner review of the PR; re-run the funnel with the margin on the owner PC.
---
📝 SESSION LOG ENTRY
Date: 2026-12-21T01:50:00+05:30
Topic: TradingEngine research joined to TradeHlt decisions, shadow only (owner: "Shadow log only", 2026-12-20)
Decision/Output: New src/research/external_research_shadow.py (python -m research.external_research_shadow): reads TradingEngine xauusd_research_asof/v1 lines and a trades.csv (via governance.identity_chain.read_trades_csv) or signal_audit.jsonl, attaches the latest research line with as_of <= row timestamp (server clock -> UTC via explicit --server-utc-offset), statuses matched/none_before/stale/not_accepted, agrees vs trade direction; writes research_shadow/v1 JSONL + exploratory summary. Imported by nothing in src/ (test-enforced). schemas.md 9.23 added. Impact manifest CH-external-research-shadow-20261220 (TRACE_OBSERVATION_JOIN, closest class; APPROVED). 15 new tests pass. Real-data check on XAUUSD week 2026-10-12 (H4 research from TradingEngine sweep, every M15 bar as a decision row): 448/460 matched, 12 none_before (first H4 not closed yet), 0 rows used research with as_of after the decision.
Belief Update / ROI / Goal: Goal: learn whether external LLM research adds edge before it gets any authority. Belief: unchanged; no economic result yet (fake LLM, one week). Knowledge ROI: medium (measurement plumbing). Action: run a real Gemini sweep over a multi-week window on the owner PC, then join to a real backtest trades.csv.
Open Questions: Pre-existing reds on this checkout, unchanged by this change: test_crt_construction_trace_envelope::test_resolver_envelope_populated_against_the_real_resolver and test_archive_manifests::test_repository_archive_ledger_is_clean. No completion manifest written while they are red.
Next Step: Owner review of the PR; real sweep + join on the trading PC.
---
📝 SESSION LOG ENTRY
Date: 2026-12-20T22:10Z
Topic: Account D firm-rule replay fixes (opt-in firm_legal TrialPolicy) and payout money view, from the FundedNext Stellar 2-Step code review
Decision/Output: Owner picked "Fixes plus money view" (2026-12-20). core.firm_rules: TrialPolicy + LEGACY_POLICY (default, every existing caller unchanged); firm_legal policy in configs/research/accounts/account_d_stellar_2step_6k.json trial_policies: FN-01 target lock with 0.01-lot fillers on the next open firm days, FN-02 size down to min($90, daily room, floor room) and STUCK below $30, FN-03 overlapping trades' open loss summed and their stops counted at admission, FN-07 daily breach only when the loss exceeds $300. FN-06: PayoutRules.option (21_days / three_day / on_demand, phases.funded.payout_options) and the money view in payout_goal (phases.money: $59.99 fee, refunded with the first reward; expected_net_per_attempt_usd). Equation rows C0.7 and C8d.6 added. Impact manifest CH-firm-trial-policy-money-20261220 (RUNTIME_DECISION_PATH_CHANGE, as 20261114-firm-goal-row-day-gate; APPROVED). 21 new tests; 72 firm/stack tests pass on Python 3.12. Rules snapshot and review report: project files fundednext_review/ (FundedNext help 17255124 page dated 2026-10-02, blog 2026-10-15).
Belief Update / ROI / Goal: Goal: know whether any candidate can pass account D and pay. Belief: the legacy replay understated pass rates (it gave back early passes and froze accounts near the floor, the funnel's main "stuck" failure), but this changes the yardstick, not the edge (CRT net about -0.019R vs about +0.19R needed). Knowledge ROI: medium. Action: re-run the account D funnel under firm_legal with each candidate AND its zero-edge twin; compare only within the same policy.
Open Questions: Filler cost -$0.50 and min_risk $30 are ASSUMED. FN-04 (funded 40% news rule) and FN-05 (funded 3% open-risk cap) not built: need a high-impact calendar source. FN-08 server DST rule unverified. Pre-existing reds on this checkout, unchanged: tests/test_equation_citation_pins.py (context_attribution.py:476 pin), 18 errors in test_fusion_veto_lifecycle / test_backtest_admission_trace (data/mt5 window CSV missing in the cloud container). No completion manifest written while they are red. Task HTML artifact / atlas index entry not created in this change.
Next Step: Owner review of the PR; then the firm_legal funnel re-run on the trading PC.
---
📝 SESSION LOG ENTRY
Date: 2026-12-20T20:45:00+05:30
Topic: Archive ledger `rehash` action for 9 unreproducible archive copies (owner chose option A)
Decision/Output: src/governance/archive_manifest.py gains action `rehash`: an appended, reasoned row re-binds an archive copy to its committed bytes; the original row stays and its mismatch becomes a warning. A rehash row must name an earlier archive-copy row, carry sha256_before and a reason, and its own hash must verify; it cannot track a stray file. 9 rows appended across 7 MANIFEST.csv files; ARCHIVE_INDEX.md entry added. 4 new synthetic tests; tests/governance/test_archive_manifests.py 16 passed.
Belief Update / ROI / Goal: none (governance mechanics; no finding or conclusion changed).
Open Questions: none.
Next Step: CI green on PR #5; owner review.
---
📝 SESSION LOG ENTRY
Date: 2026-12-20T16:05:00+05:30
Topic: Governance green floor made runnable on Linux CI (owner: "fix those")
Decision/Output: Floor on a CI-equivalent checkout went from 13 failures (3.10) to 1 (3.12). Causes, verified at source: (1) ast_sha256 pins in market_ontology.yaml match only Python 3.12 (owner venv 3.12.10) -> CI python 3.12; corpus_read_lint also differs on 3.10. (2) file sha256 pins taken from CRLF bytes on the Windows checkout: 79 decision-chain producer pins (11 files), 29 F-083 sealed artifacts, 46 archive copies; every one equals the CRLF form of the tracked LF blob -> `.gitattributes text eol=crlf` for exactly those paths, no recorded hash edited. (3) session log rotated (keep 20). (4) geometry census regenerated; 3 F-148 live_scan.py derivations adjudicated in geometry_adjudication_overrides.json. (5) claude-operating-details link README.md -> readme.md (case). (6) F-064 Evidence cites tracked sources (corpus CSV is gitignored); conclusion unchanged. (7) semantic_grounding._contained_repo_path rejects Windows drive/UNC anchors on every platform. (8) R4 model-artifact test and select_window slice test skip only when the gitignored local store is absent.
Belief Update / ROI / Goal: Goal: a CI gate that enforces something. Belief: most "hash drift" here was line endings, not content change; CRLF must be ruled out before a mismatch is called real. Knowledge ROI: high (stops false drift alarms).
Open Questions: 9 archive copies match no line-ending form of their recorded sha256_before (bytes changed at commit, likely mixed endings); owner choosing between a correction row type, leaving red, or restoring bytes from the Windows PC.
Next Step: Owner decision on the 9 archive rows; then CI green on the PR.
---
📝 SESSION LOG ENTRY
Date: 2026-12-20T15:10:00+05:30
Topic: CI installs pytest for governance green-floor and ERP harness (owner-requested, separate from PR #2)
Decision/Output: governance.yml now installs pytest pandas pyyaml numpy jsonschema; erp-test-harness.yml adds pytest. Local run on Python 3.10 with exactly those deps: harness subset 199 passed / 3 skipped; governance floor runs (previously never started) and reports 13 failed / 983 passed / 15 skipped. Failures are pre-existing, not caused by the workflow change: session log 47 entries > cap 30, decision_chain producer source drift (200 items), stale geometry census (F-148 live_scan.py), F-083 measurement-contract hash mismatches, corpus read lint, plus checkout-only gaps (gitignored models/ and data/mt5 artifacts, a Windows-path test on Linux).
Belief Update / ROI / Goal: Goal: make CI enforce something. Belief: the E-001 green floor has never actually run in CI (pytest absent), so the "curated green" set has drifted red unobserved. Action: owner decides which reds to fix or move out of GREEN_FLOOR.
Open Questions: Whether to rotate the session log and regenerate census/registry artifacts as separate changes.
Next Step: Owner reviews PR; triage the 13 floor failures.
---
📝 SESSION LOG ENTRY
Date: 2026-12-20T14:45:00+05:30
Topic: Lookahead check for swing/BOS, volatility_regime and session split (indicator-layer review follow-up)
Decision/Output: The three leaks reported by the cross-repo indicator review exist on `main` (35-feature schema: centred swing window, full-frame ATR rank, `<8/<16` session partition) but are already closed on `semanticos_impl`: FC1-A publishes swings shifted by k (`swing_high_causal_confirmed`), FC1-D binds `volatility_regime` to the rolling-200 causal rank, and FM-052 v4.0 moved sessions to `session_windows_utc` via `session_classifier`, which keeps feature windows and CRT filter bands (00-03/07-10/13-16) separate by design. Measured on XAUUSD M15 week 2026-10-12 (460 bars): all 79 canonical features prefix-invariant on semanticos_impl; on main 6 of 35 change when future bars are appended (swing_low, sweep_detected, liquidity_sweep, lower_low, break_of_structure, higher_high). Added tests/test_feature_pipeline_prefix_invariance.py (whole-vector guard); mutation check: binding volatility_regime to the global rank fails it, binding swing_high to the centred pivot trips finalize.
Open Questions: Whether models/baselines trained from `main`-era features are still in use anywhere; none retrained, no promotion.
Next Step: Owner reviews the PR; decide whether `main` should take semanticos_impl's feature layer.
---
📝 SESSION LOG ENTRY
Date: 2026-12-20T13:30:00+05:30
Topic: Findings F-142..F-148 commit check; F-148 Evidence path and stale definition pages
Decision/Output: F-142..F-148 and their evidence were already tracked at 9b297c32; tests/test_current_findings.py 11/11 pass. Owner-approved fixes: F-148 Evidence now cites `docs/analysis/live_leads_f148_20261129/README.md` (a file, not a directory) so test_epistemic_invariants [Likely] passes; rebuilt HtmlArtifacts/fm_id_values.html and fm_schema_names_aliases_formulas.html via build_definition_pages.py --write after the market_ontology.yaml change. No finding conclusion changed (DOC_DRIFT auto-fix).
Belief Update / ROI / Goal: none (pure mechanics).
Open Questions: Pre-existing failures remain: F-064 Certain evidence has no file path; archive MANIFEST sha256 mismatches (likely CRLF vs LF checkout); claude-operating-details.md links to missing docs/analysis/README.md; test_config_promotion_fixes ModuleNotFoundError config_layer in a Linux checkout (UNVERIFIED on owner's Windows venv).
Next Step: Owner decides whether to address the pre-existing governance failures.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T12:37:06+05:30
Topic: Owner-authorized Stage 3 historical economic run
Decision/Output: Recorded the owner's exact D6 instruction for ONE run with reviewed V4 and sealed driver V1. Preflight passed; process launched in a fresh attempt. Preserve 135/85/50 accounting and all scoring rules. No live trading or production changes; no completed economic results yet.
Belief Update / ROI / Goal: Technical readiness is now followed by explicit research economic authorization; frozen-scope evaluation may return qualifying regions or no qualifying region.
Open Questions: Canonical outcome reconstruction, matched B1 recosting and all frozen statistical/payout gates remain in progress. No automatic retry or post-outcome tuning. Parent lifecycle remains open.
Next Step: Monitor this single attempt and publish its verified result or explicit guard failure, preserving all sealed packages.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-23T04:17Z
Topic: Forward-test registration reconciled with the owner's review of PRs 19 and 20, dated notes added and lock renewed
Decision/Output: CH-asian-continuation-forward-prereg-notes-20261223. PREREGISTRATION.md section 8: 3,857 rules generated, 3,844 traded, 3,854 with the 10 later filters (Deflated Sharpe 0.20 with each); 0.20 is the original search, 0.42 the walk-forward harness on 236 trades. The verdict uses only mean - z x sd / sqrt(n); the honesty gate's week-bootstrap interval never decides it. Drawing whole weeks gives a 4.1% false-pass rate against 4.3% by single trades, so the z values stay. Counting starts 2026-12-24 so nothing counted predates the notes. Rule, costs, looks and bounds unchanged.
Belief Update / ROI / Goal: Goal: account D. Belief: the repeated search made +0.024 R in a walk-forward, so +0.239 R is optimistic; at +0.024 R the test passes 7% of the time. A result other than SUPPORTED is the likeliest and would not prove zero. Knowledge ROI: high, slow. Action: run the frozen rule forward, no tuning.
Open Questions: The runner has not run on a real MT5 terminal.
Next Step: Owner merges PR 19, then PR 20 (keep both entries where they conflict in this file and system_flow_atlas.html).
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-22T18:30Z
Topic: Backtest honesty gate: typed backtest inputs, a walk-forward harness and one admission check
Decision/Output: Owner asked for the BacktestInput/CostModel/PositionSizing Pydantic modules and a harness joining TimeSeriesSplit, scipy.stats.bootstrap, MLflow and OpenTelemetry. CH-honesty-gate-20261222: src/research/honesty_gate/ (contracts, engine, significance, walk_forward, gate, telemetry, CLI), configs/research/honesty_gate_policy.json, docs/research/honesty-gate/README.md, extra tradelatest[honesty_gate], test added to the ERP CI job, M30 added to research.resample. Reuses walk_prices, ComponentCostModel, rollover_weekdays and CandleLoader. The frozen 30-minute rule, its paper runner and its forward test are untouched. Tests: tests/research/test_honesty_gate.py (46). Status page: HtmlArtifacts/honesty_gate_20261222.html.
Belief Update / ROI / Goal: Goal: account D. Belief: on XAUUSD M30 the fixed rule's folds give +0.328 R with an interval above 0, yet repeating the 3,857-rule search inside each training window gives +0.024 R (interval -0.115 to +0.160). A positive interval on folds of an already chosen rule is therefore not evidence, and the gate labels it IN_SAMPLE. Knowledge ROI: high. Action: send new ideas through the gate as families; judge the frozen rule only by its forward test.
Open Questions: Should short_break_retest and other existing studies be re-run through the gate?
Next Step: Owner review of the PR into semanticos_impl.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-23T04:30Z
Topic: Honesty gate (PR 20): owner review reconciled
Decision/Output: Rule counts traced by re-running the original search: 3,857 rules with 300+ signals (same names as the gate's family), 3,844 of them scored, plus 10 filters = 3,854. The gate's repeated search declares 3,867 (3,857 + 10). Deflated Sharpe 0.20 is all 292 trades on realistic fills; 0.42 is the 236 test-fold trades from May 2024 (all 292 in the harness: 0.22). Interval labelled two-sided backtest interval; FORWARD results warn that a pre-registered test is decided by its own terms. New test: a trade from the last training candle held to the limit ends one candle before the test fold, so the gap stays one holding period. CI installs the honesty_gate extra, so the MLflow tests run. Table: docs/research/honesty-gate/README.md.
Belief Update / ROI / Goal: Goal: account D. Belief unchanged: no evidence of an edge from this file. Knowledge ROI: medium (a consistent record for the forward test). Action: none on the rule.
Open Questions: none.
Next Step: Owner merges PR 19, then PR 20.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-23T08:40Z
Topic: Honesty gate linked to the existing review log, review step and research agent
Decision/Output: Owner asked to reuse what is built. CH-honesty-gate-review-link-20261223: every gate run adds one line to the hash-chained log of tradehlt_research (gate-record; the gate's run command does it itself); review --evidence judges the file again, stores the verdict with the decision and refuses to admit unless PASS, with the hold-out check unchanged; the research agent gets read_gate_verdicts and no way to start a backtest. governance.measurement_result_log was checked and not used: its lines say a contract sealed beforehand was executed, and gate runs have none. The evidence of the two gold runs is kept in docs/research/honesty-gate/runs/ as separate files. Forward-test files untouched. Tests: tests/research/test_gate_review_link.py (9), added to the ERP CI job.
Belief Update / ROI / Goal: Goal: account D. Belief unchanged: no evidence of an edge from this file. Knowledge ROI: low (plumbing), but failed runs are now remembered. Action: none on the rule.
Open Questions: none.
Next Step: Owner review; then gate-record for the two gold runs on the PC, since results/ is not in git.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-23T10:00Z
Topic: Checkout shrunk from about 1.5 GB to 0.7 GB with no loss of information
Decision/Output: CH-data-file-shrink-20261223. The 24 docs/analysis/llm_lookup_* .jsonl files (706 MB) are tracked as .jsonl.gz (100 MB); docs/analysis/llm_lookup_packed_files.json lists the original hashes, all 24 already pinned by the packets' manifests, and scripts/maintenance/unpack_lookup_data.py (SCR-551) restores and verifies them. Removed 4 models/*/*/rr_dataset.json files byte-identical to the rr_dataset_202605_v1.json beside them; train_rr_model.py already falls back to that name. No trading code, config or active model changed.
Belief Update / ROI / Goal: Goal: smaller codebase. Belief: the size is data, not code; identical functions in src, scripts and tests are only about 1,800 lines. Knowledge ROI: low (maintenance). Action: none on trading.
Open Questions: Merge the repeated functions? What to do with archive/? Both left alone.
Next Step: Owner review; merging also authorizes removing the 4 tracked models/ files (GITIGNORE_SCHEMA.md section 3).
---
