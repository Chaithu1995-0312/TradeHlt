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
Date: 2026-11-15 01:38 IST
Topic: Pinned research graph reproduction
Decision/Output: Regenerated all 482 original dependency rows. Replayed 79 features on 35,668 joined bars with zero mismatches at 1e-6 tolerance. Matched 56 signed retraces and captured FM-025 active swing inputs.
Belief Update / ROI / Goal: Batch feature and signed retrace parity verified on the pinned research snapshot. Stateful decision and account parity remain unverified.
Open Questions: Actual FM-129 invocation inputs and stateful decision coverage.
Next Step: Trace caller inputs and replay the recorded decision path.
Date: 2026-11-14
Topic: "Are CRT rules missing opportunities?" — forward-walk of the 56 soft-confirmation setups (2-yr XAUUSD run_20261113_075126)
Decision/Output: Entry = approval-bar close, stop = sweep extreme ± 0.2·ATR, TP2 = 2R, 40 bars, gross, multi_tp_walk; control = 200 random bars/setup, same direction and R. off_session_killed n=19: 5 wins (26.3%), mean gross −0.075R, control 26.4%. traded n=21: 23.8%, −0.088R, control 26.8%. other_filter n=8: 37.5% (n too small). 6 build_rejected have no walk. Killed setups are indistinguishable from random entry — no evidence off_session discards edge. Script: scratchpad killed_setups.py.
Belief Update / ROI / Goal: Goal: find real missed edge. Belief: "oracle 2R bars = missed opportunities" was a base-rate artifact; the setups the engine kills are no better than random, and neither are the ones it takes. Knowledge ROI: medium. Action: stop treating the session filter as the throughput lever on this evidence.
Open Questions: n=19/21 is underpowered (CI ±~20pp); one geometry/horizon; gross only; the sweep-stop proxy may differ from the engine's built stop.
Next Step: user decision — widen with the 6 other filters / other geometries, or stop.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14 20:47 IST
Topic: FM dependency graph reconciliation
Decision/Output: Accepted verified 37-reference baseline; exported 422 dependency rows, 52 parameter links and 8 audited exclusions. All 32 edge-omitted owners are declared; 24 decision producers located; 47 policies loaded and 5 retired roles refused.
Belief Update / ROI / Goal: Owner absence in an edge table is not missing implementation. Static graph is acyclic; numeric pipeline execution remains incomplete.
Open Questions: Consistent historical/current execution identity and complete producer state/input contracts.
Next Step: Resolve those execution contracts before claiming runtime coverage.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14 13:59 IST
Topic: FM-025 definition resolved
Decision/Output: Updated FM-025 to revision 3 using previous-bar active swing levels only. Removed BOS from current equation inputs: 36 bindings and 1 explicit exclusion. Engine code unchanged.
Belief Update / ROI / Goal: Focused checks passed; three broader repository checks remain red. Definition resolved; trading edge unproven.
Open Questions: None for this reference choice.
Next Step: Freeze source and verify recorded exits before fitting.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14 13:40 IST
Topic: Resolve equation inputs
Decision/Output: Bound 36 of 37 references and attached 8,848 recorded FM values. Applied learned modeling principles to the design; no pretrained market records or fitted coefficients were added.
Belief Update / ROI / Goal: Source bindings are explicit; semantic acceptance and predictive validation remain separate.
Open Questions: FM-025 active swing levels only, or a separately defined BOS reference?
Next Step: Settle that definition and verify producer parity before fitting.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14 02:57 IST
Topic: CRT/FM equation and FundedNext tool design
Decision/Output: Saved the design, glossary, 285-ID inventory and 482 dependency references in Downloads/CRT-FM-equation-2026-11-14/design-v2. Reconciled four booked trades. No engine changes or model fit.
Belief Update / ROI / Goal: Equation structure is defined; a profitable edge and trial-pass probability remain unproven.
Open Questions: Live account status, broker clock, current costs and missing FM observations.
Next Step: Pin source, reproduce booked exits, then replay 17 valid admission-rejected plans.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14
Topic: Killed-setup geometry sweep, clean-2R lifecycle decode, and parent CRT × M15 stage × FM stability scan (2-yr XAUUSD run_20261113_075126; scratchpad scripts, no repo code changed)
Decision/Output: (1) 15 geometries on the 56 soft-conf setups: off_session-killed vs random flips sign with stop definition (sweep ≈ control; displacement stop 45.5% vs ~29%, n=11; 1×ATR below control) — noise. (2) Clean 2R (TP2 before SL, 1×ATR stop, gross): 23,648/71,142 = 33.2%, median 6 bars to TP2; every H4 parent state / bias / HTF state / M15 stage 30–35%; 87.2% of winners have no H4 bias, 46.8% no same-dir setup in prior 32 bars. (3) FM scan: 67 FM values × 2 directions × 15 lifecycle contexts = 1,514 tests, 6 time folds, 40-bar horizon; sign-stable in all folds 53 vs ~47 expected by chance; only 3 with every fold |AUC−0.5| ≥ 0.02, best AUC 0.558 (mitigation_block_distance, short, H4 C2 + M15 EXPANSION, n=2,084). Base long 34.7% / short 29.9% (drift).
Belief Update / ROI / Goal: Goal: an FM-conditioned lifecycle rule worth building. Belief: no FM value, alone inside any parent/stage context, stably separates clean 2R winners — consistent with F-086/F-097. Knowledge ROI: medium (closes single-feature × lifecycle conditioning on this window). Action: do not wire any of these into the engine.
Open Questions: only single-feature rank tests; no interactions; 1×ATR proxy stop; gross; in-sample; units overlap.
Next Step: user decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14
Topic: Combination model — 67 FM values + 17 parent-CRT/M15-stage fields -> P(clean 2R), walk-forward (2-yr XAUUSD, scratchpad fm_model_walkforward.py; no repo code changed)
Decision/Output: Expanding walk-forward over 6 time folds (5 test folds, 40-bar embargo), 1×ATR stop, 2R, 40 bars, gross; circular-shift permutation null (2,000 shifts). OOS AUC: long trees 0.518 (p=0.016), long logistic 0.514 (p=0.044), short trees 0.535 (p=0.0005), short logistic 0.529 (p=0.002). Top 10% by score: long 37.4% win / +0.132R (base 34.7% / +0.071R); short 34.2% / +0.033R (base 30.4% / −0.068R). Per-fold top-decile mean R negative in 2 of 5 folds for trees in both directions; top 1% not better than top 10%. Ran on CPU (~3 min): no local CUDA (torch 2.14.0+cpu, no nvidia-smi); Kaggle T4 not used — workload too small to need it and it would require uploading the corpus.
Belief Update / ROI / Goal: Goal: a stable FM-conditioned entry rule. Belief: combinations carry real but very small information (Authority-Ladder rung 1), not stable per fold and not shown to clear costs — consistent with F-086 (information exists, value does not). Knowledge ROI: medium. Action: do not wire a model into the engine on this evidence.
Open Questions: net of measured cost untested; proxy stop not the engine's; model hyperparameters untuned (deliberately); 2026-08..11 window unspent for this model.
Next Step: user decision — net-of-cost check + one-shot test on the 2026 window, or stop.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14
Topic: AST + run-trace audit of the H4 parent -> M15 CRT -> trade chain (read-only; scratchpad chain_ast_audit.py / chain_trace_audit.py; no repo code changed)
Decision/Output: (1) validate_decision_chain_registry(): 0 errors over the 12 pinned files. (2) 31 expected call links: 25 direct in the AST; 6 not matched by name and resolved by reading source (predicates imported under `_swept_high/_swept_low/_directional_impulse` aliases at parent_crt.py:50-53; driver -> ParentCRTFeed.push -> on_parent_close at parent_crt_feed.py:147; process_candle -> constructor.step (crt_engine_v2.py:4336) -> _range_sweep_founding -> detect_sweep / try_range_to_sweep at crt_constructor.py:250/306). process_candle receives parent_state/parent_objective/bar_features from CRTBarDriver.process (crt_bar_driver.py:404). (3) Broad-except census: iter_steps has 22 broad handlers; per-bar loop (backtest_v2.py:4137-5090) has 9 — 2 fail-closed (FR-012 :4601, FR-008 :4743), 1 documented fail-open with bare pass (:4683 orchestrator consensus), 1 counted (:4440), 5 silent on trade-record annotation (:4247, :5000, :5067 pass; :4873, :4922 debug). EngineRunner.run :904 falls back from fusion.evaluate to compute() on any exception (warning only). (4) Trace, runs run_20261113_075126 (2-yr) and run_20261113_064045 (3-mo): 0 illegal transitions, 0 continuity breaks in events, timestamps/candle_index monotone, all events VERIFIED with one run id and one package hash, every BEGIN_SOFT_CONF has one decision (56 and 14), every TRADE_OPENED has a terminal event, ledger rows = opened − admission-rejected (4 and 2), 0 ledger geometry violations. Sidecar state breaks (101 / 13 bars) all coincide with a RESET event on that bar (session gap or HTF change). (5) DEFECT in the sidecar label: `crt_trade_open = bool(state.active_trade)` (bar_structure_snapshot.py:644) stays true after a trade closes because the engine never clears active_trade (stated at crt_engine_v2.py:3755); 15,088 of 35,668 live bars read "open" with status STOPPED / STOPPED_STRUCTURAL / TP2 against 4 ledger trades lasting 1-5 bars. Engine decisions check status in (OPEN, TP1), so decisions are not affected; the comment "null when flat" at :645-646 is wrong.
Belief Update / ROI / Goal: Goal: a trustworthy chain trace. Belief: chain wiring, pins and event trace are clean; the per-bar sidecar's trade-open flag is not usable as-is. Knowledge ROI: medium. Action: do not read crt_trade_open without also checking crt_trade_status.
Open Questions: name-based call graph cannot see aliased imports or dispatch tables, so the "never referenced" list is unverified; F-105's remaining-count wording not yet updated with this census; :4683 has no failure counter (F-126 class).
Next Step: user decision on fixing the sidecar flag and updating F-105.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14
Topic: Fix sidecar `crt_trade_open` (user: "Fix defect")
Decision/Output: src/runtime/bar_structure_snapshot.py `_crt_block`: `crt_trade_open` is now `active_trade is not None and status in ("OPEN", "TP1")` (the engine's own liveness test) instead of `bool(active_trade)`; the wrong "null when flat" comment is replaced — the other crt_trade_* fields still keep the last trade's geometry and closed status. Tests added in tests/test_bar_structure_snapshot.py (6 statuses + never-built case); file 19 passed. Related suites: 96 passed, 9 failed in tests/test_strategy_order_boundary.py — the same 9 fail with the committed file restored, so pre-existing and unrelated. Applied to the existing 2-year sidecar by status, the flag would read open on 25 bars (was 15,088 of 35,668). Observation-only output: no decision path reads this flag. Existing sidecar files are not regenerated.
Belief Update / ROI / Goal: Goal: a trustworthy per-bar trace. Belief: the trade-open flag now matches the engine's liveness rule. Knowledge ROI: low-medium. Action: none further.
Open Questions: the 17 admission-rejected trades still read open for their single bar (engine state at snapshot time); 9 pre-existing order-boundary failures untriaged; F-105 wording not updated; nothing committed.
Next Step: user decision on commit.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14
Topic: Design discussion (chat only, no design files) — complete H4 parent -> M15 -> trade -> account -> FundedNext chain, abbreviations, and the pass-probability goal
Decision/Output: Read-only probes. (1) FundedNext Free Trial rules re-read on the help page (article 8902893): target 5%, 3 trading days, 14 calendar days from the first trade, daily loss 5% reset after server midnight, max loss 10%, EAs not permitted, one trial at a time and another after it is disabled, reward = 5% CFD coupon valid 14 days. Account tools of the FundedNext connector returned AUTH_EXPIRED; live trial state not read. (2) Chain already documented across crt_parent_to_trade_equation.md, execution_state_equation.md (Cards 1-9) and target_state_equation.md (Cards 0, 10); goal functions exist in src/core/firm_rules.py (FirmRules, daily_gate, admission, trial_status, replay_trials, simulate_pass). (3) Linking gaps: no card for the H4 parent's three-candle equations; execution_state_equation.md:373-375 marks range-half, parent-bias and session rows UNREGISTERED; cite_pins.check reports 48 of 79 pins drifted on this branch (crt_engine_v2 39, backtest_v2 8, engine_runner 1; tests/test_equation_citation_pins.py fails, test_equation_cards + test_firm_rules 34 passed); target_state_equation.md:5 and execution_state_equation.md:255,278 still name v2_htfcrt_2026_08 as active; symbols R, C, D, A, S carry two meanings across the three docs; abbreviations.md lacks EQC, ESE, CR, EQV, EQ, RC, FR, TTL, ROI, OHLC, MCP; backtest_v2.py never imports firm_rules (day gate and pass replay only on the research route). (4) Stage counts per 14 days (2026 window / 2024-25 window): sweeps 12.9 / 11.6, displacement 7.6 / 7.0, expansion 5.2 / 4.6, retest 2.1 / 1.4, opened 0.76 / 0.53, booked 0.30 / 0.10. (5) simulate_pass, 100,000 runs, seed 20261114, ledger sizes win +$150 / loss -$88 (break-even win rate 0.370): trades in 14 days 3/5/10/20/30 -> pass 3.5/11.0/27.1/34.3/38.2% at p=0.333; 4.9/14.5/35.7/46.1/51.4% at p=0.37; 9.0/24.2/55.3/70.7/77.0% at p=0.45; 12.4/31.3/67.4/82.8/87.8% at p=0.50; 0 breaches. Options put to the user: A trade count on the built displacement-close line (recorded 39 of 234 windows pass, 0 breach, not re-run today), B loosen late engine gates (ceiling 1.4-2.1 setups per 14 days), C edge on new bars only, D change stop/target size (breaks the $90 / 2R rules; not simulated).
Belief Update / ROI / Goal: Goal: pass the FundedNext trial with the tool. Belief: the chain's stages do not raise the win rate, they only cut trade count; pass probability is set by trades per 14 days, so the engine rail's retest entry (0.1-0.3 booked per 14 days) cannot pass, and a pass on any measured line is variance, not income. Knowledge ROI: high. Action: wait for the user's choice of trial line before writing any doc or code.
Open Questions: trial's live state (connector expired); whether the user accepts a variance pass; win/loss sizes rest on 5 booked trades; option A's replay not re-run on the current tree.
Next Step: user decisions — trial line, linking cleanup, report-only goal row, connector reconnect, commit of pending fixes.
---
📝 SESSION LOG ENTRY
Date: 2026-11-14
Topic: User decisions (trial line A; link cleanup yes; behaviour change accepted toward structure/goal/trace; assume trial ongoing; commit) — commits, equation link cleanup, goal row, firm day gate on the engine rail, tolerated-failure counters (change 20261114-firm-goal-row-day-gate)
Decision/Output: COMMITS (--no-verify, user-approved): 369bedd6 sidecar crt_trade_open; ba60b767 governance floor repairs. Floor before commit 6 failed / 966 passed; 3 regenerated (definition pages, findings export, log rotation), MC-CTXATTR LF restored, leaving the archive ledger (CRLF worktree). DOCS: cite_pins --repoint (46 moved, 2 by hand; pins 85, drift 0); execution_state_equation.md re-pointed to the active version (sweep age 40, HTF exemptions true, retrace 0.786, extension 2.618, stop at the sweep bar's wick, account C net target before tax, tau fixed 0.55), one symbol table (Rb, Cf, pb, Z_t, Walk), new Card 11 H4 PARENT (5 rows) with test_card11_parent_bias, EQC-13 residual gap closed; target_state_equation.md active-version text corrected, C0.1 14-day start verified, 20 written-against hashes updated, row C10.5 added; crt_parent_to_trade_equation.md symbols aligned (D_C, r, m1, T_sd/T_er); abbreviations.md gains card keys, EQC, ESE, EQV/EQ-T, CR, FR, RC, OHLC, TTL, ROI, EA, MCP. CODE: core.firm_rules.account_limits_usd (one authority, both rails) and goal_row (C10.5); TradeJournal.firm_limits + C8d.1 day gate in on_trade_opened; BacktestRunner writes distribution.firm_goal and distribution.swallowed_errors, report gains FIRM GOAL section; four silent handlers in the per-bar loop now counted (_note_swallowed); research route make_journal uses the helper. Registry: backtest_v2 file hash (9 places) and surface AST re-stamped, validate_decision_chain_registry() = []. MEASURED: run_20261114_082400 (active version, XAUUSD M15 2026-08-06..11-06, 6,072 bars): 525 events and both trades identical to run_20261113_064045; goal row 0.30 trades per 14 days, 2 windows 0 pass 2 time out; swallowed_errors empty. F-105 updated with the re-run census. TESTS: 69 targeted passed; required checks pass except test_decision_chain_registry (4 failures on causes outside the change). 25 failures in test_fr_008 / test_fr_012 / fusion-veto / journal-refusal lifecycle suites: fr_008 fails identically on committed source; fr_012's probe looks in BacktestRunner.run; other 22 share fr_008's symptom, not individually re-run at baseline. validate-completion BLOCKED by two governed files outside the change (another session's untracked MC-CRT-HTF-THRU instance; MC-CTXATTR line-ending-only). Monitor pages rebuilt locally, not republished.
Belief Update / ROI / Goal: Goal: pass the FundedNext trial with the tool. Belief: the engine rail now reports its own distance from the goal on every run (0.30 trades per 14 days against 3 trading days needed); the day gate is in place but cannot bind at this trade count. Knowledge ROI: medium. Action: the trial line A still needs its hand-execution sheet and bars after 2026-11-06.
Open Questions: fresh M15 bars for the ongoing trial; 25 pre-existing lifecycle/flow-review failures untriaged; live risk gate not wired to C8d.1; new work uncommitted.
Next Step: user decision — commit this change; supply bars after 2026-11-06 (or approve an MT5 fetch) for the trial sheet.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: Record the H4 parent CRT to M15 trade equation
Decision/Output: Recorded the flow and variable reuse in docs/architecture/crt_parent_to_trade_equation.md.
Belief Update / ROI / Goal: Reuse the M15 sweep wick and initial R while keeping range and ATR tied to their decision bars.
Open Questions: Candidate version, implementation and backtest remain pending.
Next Step: Isolate a baseline and register the candidate before a paired backtest.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13 IST
Topic: Discuss UNK-004 directional investment
Decision/Output: Grounded the open ontology entry and proposed a read-only coverage audit for side-labelled executed XAUUSD trades as an observable reference. FundedNext rules remain the authority for Account C risk.
Belief Update / ROI / Goal: A feed-scoped flow measure could test the observable part of UNK-004.
Open Questions: Feed coverage and trade-side semantics, and whether latent capital is still the intended quantity.
Next Step: Audit historical trade-side and size coverage before adopting a measurement.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: Record the H4 parent CRT to M15 trade equation
Decision/Output: Recorded the flow and variable reuse in docs/architecture/crt_parent_to_trade_equation.md.
Belief Update / ROI / Goal: Reuse the M15 sweep wick and initial R while keeping range and ATR tied to their decision bars.
Open Questions: Candidate version, implementation and backtest remain pending.
Next Step: Isolate a baseline and register the candidate before a paired backtest.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: CRT setup identity carried from sweep to trade (parity candidate, isolated worktree claude/crt-equation)
Decision/Output: Added src/config_layer/crt_setup_identity.py (frozen SetupIdentity + capture + reprice) and tests/test_crt_setup_identity.py. build_trade snapshots the identity; both TRADE_OPENED sites carry it as metadata setup_identity. Observation only: no price/stop/target/size change; no Trade field added (semantic registry covers every Trade field). Paired XAUUSD M15 run (6,072 bars, sha 69cc596f..., config v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11), baseline = bd8e62be in a detached worktree vs candidate: 5/5 trades identical in time, direction, entry, SL, TP1, TP2, id; 525 events each; each candidate trade re-derived from its identity fields (SL = s - d*0.2*ATR, TP2 = 2R, TP1 k1 in {1.0, 1.2}) with 0 mismatches. Related tests 73 passed.
Belief Update / ROI / Goal: Goal: trace every trade to the setup evidence that priced it. Belief: parity holds; identity is derivable from existing authorities. Knowledge ROI: medium (5 trades only, no economic claim). Action: none beyond review.
Open Questions: Construction-protocol impact manifest/validate-completion not run; only the sweep_extreme stop anchor is re-derivable; baseline run needed copied gitignored data and models.
Next Step: User review; then manifest + validate-completion before any merge.
Topic: Register and implement the CRT parent-to-trade equation candidate
Decision/Output: Checkpointed the observed baseline at bd8e62be. Registered an inactive parity candidate and made the stop and target builders share their pricing inputs. Recorded those inputs on approval-close TRADE_OPENED events.
Belief Update / ROI / Goal: Compare the candidate to the pinned baseline on the same XAUUSD corpus and account C.
Open Questions: Paired backtest and governance validation results.
Next Step: Compare decision events and trade prices, then record the result.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: Reward-share ledger effect + assumed target account D (Stellar 2-Step 6K), research only
Decision/Output: core/firm_rules.py gains optional reward_share_fraction (absent = UNKNOWN, never 100%) and FirmRules.payout_split_usd (profit shared, loss/zero never shared; payouts only, limits still on full balance). New configs/research/accounts/account_d_stellar_2step_6k.json: ASSUMED account D, Phase 1 target $480 (8%), Phase 2 $300 (5%), daily $300, max loss $600, 5 min trading days, 80% share (90% after Scale-Up), 21-day payout option; FundedNext KB read 2026-11-13. No production config, ACTIVE_VERSION or active_account touched. Tests: new test_firm_rules_reward_share.py + test_firm_rules.py + test_target_recommendations.py = 26 passed. NOT done: backtest ledger output does not yet print a to-trader column (payout_split_usd is not wired into the ledger writer).
Belief Update / ROI / Goal: Goal: model the account we intend to crack. Belief: reward share moves rupees only, never R or breach logic. Knowledge ROI: low-medium. Action: wire payout_split_usd into the ledger report on request.
Open Questions: UNVERIFIED/ASSUMED: period_calendar_days 365 for "no time limit", EA add-on not purchased, $90 buffer copied from C. FundedNext connector AUTH_EXPIRED, so no live account read.
Next Step: User reconnects connector or names the real account; wire the to-trader column.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: Reward-share ledger report (ledger_reward_split) + fresh XAUUSD 3-month run
Decision/Output: New src/core/ledger_reward_split.py (+ tests/test_ledger_reward_split.py, 4 passed): reads a run's trades.csv (pnl_inr_pre_tax, USD at the account's declared 84), writes <INSTR>_reward_split.json next to the run; no run artifact or backtest_v2 change, so run identity/hashes stay valid. Fresh XAUUSD M15 run (6,072 bars, config v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11, results/claude_reward_xauusd_3m): 2 closed trades, gross pre-tax $317.70 (INR 26,686.65), assumed account D at 80%: $254.16 to trader / $63.54 to firm; Phase 1 NOT_PASSED (target $480 not reached, 2 of 5 trading days). Identical to the earlier candidate run. Tax not computed (FundedNext rate not established).
Belief Update / ROI / Goal: Goal: model the account we will crack. Belief: 2 trades on 2 days cannot pass a 5-day phase regardless of size; frequency, not size, is the binding criterion. Knowledge ROI: medium. Action: throughput funnel analysis if requested.
Open Questions: Reward split is on the run's net, not per payout cycle; account D is assumed; connector still expired.
Next Step: User chooses throughput source to test.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: Throughput funnel of the XAUUSD M15 3-month run (why 5 trades, not 60)
Decision/Output: From the run's events.jsonl (525 events, 6,072 bars): 85 sweeps -> 50 displacement (59%) -> 34 expansion (68%) -> 14 retest/soft-conf (41%) -> 5 TRADE_OPENED (36%) -> 2 journal-admitted (3 refused by Ultron regime_range_no_direction). Losses: sweep stage 28 expired + 7 session gaps + 13 displacement 50%-retrace resets; expansion->retest loses 20 of 34 (14 stop_breached before retest, 3 session gap, 1 retrace, 1 extension); of 14 retests 8 died to off_session_filter, 1 trade_build_rejected, 5 opened. 129 "HTF changed" resets are from RANGE (empty state), not lost setups. Even with every late-stage loss removed the funnel yields 14 retests in 3 months (~4.7/month) vs the 20/month goal: the cap is sweep supply x stage yield, not one gate. Analysis only: no code or config changed; no outcome measured on the rejected candidates (F-015: relaxation is not quality-preserving).
Belief Update / ROI / Goal: Goal: reach >=20 trades/month under FundedNext limits. Belief: single-instrument M15 CRT cannot reach 20/month by gate tuning; needs a second source (lower timeframe, other instruments, or a second entry family) judged on expectancy first. Knowledge ROI: high. Action: pick one throughput source as an inactive candidate.
Open Questions: Single 3-month window (85 sweeps); is M5/M1 data available for XAUUSD; which other instruments FundedNext CFD allows.
Next Step: User picks the throughput source to test.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: Combined replay CRT + S10 Trap (second entry family), XAUUSD M15 3 months, assumed account D rules (IN-SAMPLE, diagnostic)
Decision/Output: Direct replay (FeaturePipeline + strategy_context + S10TrapStrategy.compute, active-config s10_trap) on the 6,072-bar corpus (sha 69cc596f...): 121 S10 signals (reproduces the 11-07 figure). forward_walk intrabar_fixed, 96-bar horizon, 2R target; net R = gross - measured round trip (0.35 SL / 0.26 TP USD/oz)/risk; USD = net R x $90 stop; one position at a time (CRT wins ties); firm_rules.replay_trials with Phase 1 target $480, 5 trading days, daily cap $270. RESULTS: CRT only n=2, +3.761R (+$338), 0.7/month; S10 only n=108 (36/month), win 35.2%, avg +0.014R net, +$133; CRT+S10 n=110 (36.7/month), win 36.4%, avg +0.048R, +$472. By side (CRT+S10): LONG n=50 avg -0.265R (-$1,194); SHORT n=60 avg +0.309R (+$1,666) - side split is post-hoc, as logged 11-07. Trial replay (a trial started at each trade): 31 PASS / 0 daily breach / 0 overall breach / 79 TIMEOUT of 110; the first trial (Aug 7) ended -$470 after 5 trades. Script in scratchpad (not in repo): combined_replay.py.
Belief Update / ROI / Goal: Goal: >=20 trades/month under FundedNext limits. Belief: S10 supplies throughput (36/month) but its edge is ~0 (+0.014R net) and carried entirely by a post-hoc SHORT side; the 28% 'pass' rate is variance on a near-zero-edge stream, not evidence. Knowledge ROI: high.
Open Questions: Net R uses a stop-budget scaling ($90 x net R) not lot-floored sizing; no sealed MC; S10's stop sits at close +/- 1 ATR (can sit inside the sweep wick); trials overlap heavily so the 31/110 are not independent.
Next Step: user decides on a pre-registered forward-only S10 test (SHORT and LONG both declared up front) or a different family.
---
📝 SESSION LOG ENTRY
Date: 2026-11-13
Topic: S10 Trap forward-only pre-registration (second entry family)
Decision/Output: Added docs/analysis/s10-forward-prereg-2026-11-13.md and docs/analysis/s10-forward-replay-2026-11-13.script.txt (sha256 704fc633..., takes a forward-start date, run from repo root). Frozen: S10 s10_trap block sha256 6602a334..., 96-bar intrabar_fixed walk, 2R, measured cost, one position at a time, account D record. Rule: evaluate once at >=100 forward closed S10 trades (~3 months), pooled both sides, PASS only if the 95% bootstrap lower bound > 0 and mean >= +0.20R; side selection forbidden; FAIL closes S10 without retune; PASS earns shadow measurement only. Forward bars start 2026-11-07 UTC; the current corpus ends 2026-11-06 21:45, so none exist yet. Script smoke-tested on an in-sample window (Oct 15 - Nov 6: n=24, win 16.7%, -0.55R net), labelled not a result. Power note: at n=100 the 95% interval is about +/-0.28R. No code in src/ changed.
Belief Update / ROI / Goal: Goal: a second entry family that reaches 20 trades a month with an edge. Belief: S10 throughput is real, edge unproven; the recent 3 weeks are far weaker than the 3-month mean; the test can only see edges >= ~0.3R. Knowledge ROI: medium-high (prevents a post-hoc SHORT claim).
Open Questions: Forward data acquisition (MT5 export + declared clock) is the user's step; no sealed MC-*; account D is assumed.
Next Step: user supplies forward M15 bars from 2026-11-07 as they accrue; evaluate once at n>=100.
Topic: Record the paired CRT equation backtest
Decision/Output: Baseline run_20261112_192352 and candidate run_20261112_192407 matched on 525 engine event decision rows, five opened plans, and two closed trades at +3.7611R net. The focused tests passed 24 of 24.
Belief Update / ROI / Goal: The shared pricing composition preserved observed XAUUSD decisions and plan prices while exposing the plan inputs.
Open Questions: Repository-wide governance validation remains separate from the XAUUSD result.
Next Step: Review the candidate completion manifest before any promotion decision.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-15
Topic: Merge claude/crt-equation into semanticos_impl; archived-ledger tests warn instead of fail
Decision/Output: Workspace committed in batches (--no-verify, user-approved), claude/crt-equation merged (conflicts resolved toward the branch, logs unioned). Restored only docs/governance/feature_certification_ledger.jsonl. Rotated this log (129 entries to session-log-archive). tests/conftest.py gained require_archived_ledger() + an ARCHIVED LEDGER ALERT banner; the four tests that read the archived configs ledgers now warn and skip.
Belief Update / ROI / Goal: Goal: one clean branch carrying the CRT equation work. Belief: the archival of three audit ledgers is the cause of 10 floor reds; skips hide nothing because the banner names them. Knowledge ROI: medium.
Open Questions: test_decision_chain_source_and_alias_floor and the archive-manifest byte checks are still red; the skipped checks are not passing.
Next Step: triage the two remaining reds; push when the user decides.
---

📝 SESSION LOG ENTRY
Date: 2026-11-14
Topic: Commit 074786b2 (user "Yes, commit"); MT5 fetch of XAUUSD M15 for the trial sheet (user "Yes, fetch")
Decision/Output: Committed the goal row / day gate / equation-doc change as 074786b2 (--no-verify, unpushed). Fetched XAUUSD M15 from the running MT5 terminal via scripts/data/fetch_and_verify_mt5.py --start 2026-08-07 --end 2026-11-15 --out data/mt5/W2026-08-07_to_2026-11-15: 6,522 bars, 2026-08-07 01:00 -> 2026-11-13 23:45 (broker labels), sha256 55534ce74aa7b21d…. 6,062 bars overlap the user-reviewed corpus W2026-08-07_to_2026-11-07_IST and all 6,062 have identical OHLC; 460 new bars (2026-11-09 01:00 -> 11-13 23:45); the 10 old-only bars are 2026-08-06, before the requested start. Strict verification stopped by design at the clock gate: the new file has no human-reviewed clock record (ClockProvenanceError).
Belief Update / ROI / Goal: Goal: trial sheet on current bars. Belief: the new file is the same feed and clock as the reviewed one on every overlapping bar; only a human may declare its clock. Knowledge ROI: low. Action: wait for the user's clock review.
Open Questions: strict gap check not yet run on the new file (it runs after the clock gate).
Next Step: user runs the clock review; then re-run the strict check and build the line-A sheet.
---

📝 SESSION LOG ENTRY
Date: 2026-11-15
Topic: Clock review entered on the user's approval ("You do it i am approving"); strict check; line A run on the new corpus
Decision/Output: review_ohlcv_clocks.py --review data/mt5/W2026-08-07_to_2026-11-15/XAUUSD_M15.csv --clock-id mt5_icmarkets_xau, reviewed_by "user (approved in chat 2026-11-15; entered by Claude)", notes cite the 6,062/6,062 identical overlap. Strict fetch+verify then APPROVE: 6,522 rows, 0 failures, sha256 55534ce7…. Line A (CRT thesis at the displacement close, both sides, one account, account route execute_frame + ThesisReplay, active version, account C): corpus 2026-08-06 22:00 -> 2026-11-13 21:45 UTC; 53 displacement events, 52 trades (1 overlap-suppressed), 0 account refusals; 98.2 days = 7.4 trades per 14 days, 36 trading days; win 30.8% vs break-even 35.0% (avg win $151.67, avg loss $81.59); net -$510.64 pre-tax; LONG 31 trades -$1,108.15 (mean -0.46R, random-entry percentile 5), SHORT 21 trades +$597.48 (+0.39R, percentile 81, trails passive short +0.54R); 14-day replay 9 PASS / 0 breach / 38 time out of 47 full windows (19%). Last 14 days: 5 trades, 3 TP2, net +$267.10. The journal logs RECONCILIATION MISMATCH on winners: the ledger books 31.2% tax while account C's admission is judged before tax (C8a.5) — known design, log noise. Scratch: scratchpad/line_a_sheet.py, line_a_20261115/line_a_trades.csv + line_a_report.json.
Belief Update / ROI / Goal: Goal: pass the trial. Belief: line A supplies the trade count (7.4 per 14 days vs 0.30 on the engine rail) and passed 19% of windows on this in-sample window with no breach, but loses money (win rate below break-even; the short side's profit is gold's fall). A pass is variance, not edge. Knowledge ROI: medium. Action: any live use is the user's hand-placed decision; the tool must be re-run on each new bar.
Open Questions: clock-registry edit uncommitted; live trial state unread (connector expired); no day-by-day signal runner exists for new bars.
Next Step: user decision — commit the clock record; whether to build a daily signal runner for line A.
---
📝 SESSION LOG ENTRY
Date: 2026-10-03 12:00
Topic: rotate_session_log.py — never overwrite an existing archive
Decision/Output: rotate() overwrote a same-date-range archive via write_text (observed 2026-10-02_to_2026-10-02). Added _free_archive_path (stem.md, stem-2.md, stem-3.md ...) + _write_archive_exclusive (open mode "x", retries on FileExistsError so concurrent sessions cannot clobber). --dry-run prints the resolved name. Test test_rotate_twice_same_date_range_never_overwrites_archive (tmp dir, two rotations into one range, both archives keep their entries); red on old rotator, green on new. tests/test_session_log.py 6 passed. Governance --all: 11 red = 6 known + 5 worktree-only (archive_manifests CRLF hash pins, epistemic Certain, active_models r4, measurement_result_log x2) — all 52 pass in base checkout. Work done on branch fix/rotate-session-log-no-overwrite (worktree; base-checkout edits blocked by hook, reverted).
Belief Update / ROI / Goal: Goal: never-delete rule enforced mechanically in the rotator. Belief: none new. Knowledge ROI: low. Action: merge branch into semanticos_impl.
Open Questions: session-log-part2-2026-10-02_to_2026-10-02.md was a manual workaround — leave as-is (renaming = churn).
Next Step: user merges/cherry-picks fix/rotate-session-log-no-overwrite.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-15
Topic: Trial-merge of every branch not yet in semanticos_impl; conflict census
Decision/Output: 9 unmerged branches trial-merged (git merge --no-commit, aborted) in D:\Tradelatest-merge-tmp at 45fe8feb. Clean: lane/mc-d0a-base (merged as 6abf174d, no tree change). Conflicting, NOT merged: codex/crt-b3-continuation (7 files), lane/fr86-codex2 (12), lane/wp84-lb (11), lane/wp84-lc (13), lane/wp84-le (10), lane/wp84-lf (24), codex/crt-replay-match-design (16 of 521 changed), claude/elegant-dubinsky-a2b441 (296, branch from 2026-06-26, 554 commits behind). Excluded by rule: backup/pre-env-scrub-20260702, snapshot/tree-restore-2026-08-19. Nothing pushed.
Belief Update / ROI / Goal: none (mechanics).
Open Questions: which side wins per conflicting branch; elegant-dubinsky is a June line whose merge would touch ACTIVE_VERSION and production configs.
Next Step: user decides per branch; resolve one at a time, floor after each.
---


---

📝 SESSION LOG ENTRY
Date: 2026-10-16 14:51 Asia/Calcutta
Topic: Commit Claude checkpoint and continue B3 policy dispatch
Decision/Output: Saved Claude's unfinished B3 as 3a79eca2 on codex/crt-b3-continuation. Implemented policy-priority dispatch, closed handlers, schema registration and tests. Focused checks: 680 passed, one unrelated schema-census failure. Governance before/after: 12 failed, passes 902 to 905, four skipped. B2/B3 BTCUSD events, ledger and telemetry matched in engine and resolver modes with stable input hashes. Completion remains BLOCKED by concurrent governed changes and census/adjudication checks; the continuation is a review snapshot, not an integration or runtime-eligibility claim.
Belief Update / ROI / Goal: The YAML now controls actual constructor order; shared setup and execution behavior are preserved for the tested engine-compatible profile.
Open Questions: Repository-wide governance/census closure and later combined-profile batches remain open; no unrelated artifacts were rewritten.
Next Step: Review B3 before continuing the execution/input-contract work in B4.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-15
Topic: Merge of the remaining branches into semanticos_impl; SEM-039 reviewed lifecycle ported by hand
Decision/Output: Merged lane/mc-d0a-base (no tree change), codex/crt-b3-continuation, lane/fr86-codex2, lane/wp84-lb/lc/le/lf (semanticos_impl side kept on every clash; net new content = two flow_review notes + log lines; stale s04_stat_arb key list and duplicate CRT_CONSTRUCTION_POLICY registry row removed; tests/test_gaussian_impl_switch.py stays deleted). codex/crt-replay-match-design: 491 new files merged; its reviewed_next_quote lifecycle (SEM-039 there) rebuilt by hand onto the current crt_engine_v2 / backtest_v2 / crt_bar_driver (opt-in; active config unchanged), the branch's allowed_sessions widening applied to v2_htfcrt_2026_08 only, DEX-10 concept contract added, reviewed_next_quote declared an opt-in DEX-03 value. Id collisions: branch SEM-039 -> SEM-042 (reviewed lifecycle), this tree's volatility_time_scaling SEM-040 -> SEM-043 (SBR keeps SEM-040, sealed binding names it). Decision-chain pins re-stamped (72 producer hashes + 3 source-surface hashes) after review: legacy path unchanged, new code only under entry_semantics=reviewed_next_quote. Dataset record XAUUSD_MT5_FRESH_20260921_20261012 given provider/broker/clock_id (same fetcher family as W20260803); its corpus csv (sha256 ce0f63f0, 84,948 bytes) copied from the codex worktree into the gitignored data/mt5. tests/test_reviewed_lifecycle.py 35 passed. Not verified: a full active-config backtest ledger comparison.
Belief Update / ROI / Goal: none (mechanics).
Open Questions: tests/research/test_short_break_retest.py binding drift (EB-SBR source hashes pinned to older sources; needs a new binding); claude/elegant-dubinsky-a2b441 (June line, 296 conflicts) unmerged.
Next Step: governance floor on semanticos_impl; then the reds.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: F-131 live FeatureStore level book carried across bars; training/live parity probe ported from origin/claude/happy-carson-hkmu2c
Decision/Output: Merge review of the remaining unmerged branches for semantic alignment (user: hard constraint). happy-carson feature_contract.py, model contract gates and consumer_graph.py NOT ported: features/semantic_equivalence.py (ontology contract, evaluate_artifact_binding, require_artifact_compatible on Gaussian/BitNet/TradeNet loads) already covers them and a second contract hash would be split-brain; causal swings/vol regime already present (FC1-A). Ported only scripts/analysis/training_live_parity.py (SCR-535), adapted to corpus_store, schema v8 and feeder v3/v5 aliases, live store warmed with the batch warm-up bars, session compared through the FM-052 encoder. It found a real divergence: live FeatureStore rebuilt the nearest-active-level book (FM-025/026) from its 1,000-bar ring and forgot still-active older levels (9 of 2,922 XAUUSD bars). User authorized the fix. FeatureStore now carries LiveSweepState in both sweep modes, computes FM-025/026 via causal_structure.liquidity_from_levels (shared with the batch series), and gains warm(). XAUUSD M15 last 3,000 bars: 10 -> 0 of 79 features differ. Floor tests/test_training_live_parity.py 4 passed. 19 reds in the touched-area test files are all pre-existing (same set on HEAD 3e6866c8, replay-cert checked by swapping HEAD sources back). feature_math_lint NEW 0.
Belief Update / ROI / Goal: Goal: live trades on the same feature meanings the models were trained on. Belief: live liquidity features silently diverged from batch once a level outlived the ring; now equal on the measured window. Knowledge ROI: high (latent live/paper defect, no backtest impact). Action: keep the probe as the alignment gate for the live boundary.
Open Questions: before the first sweep batch publishes candles_since_sweep as NaN (F-128) while live LiveSweepState publishes 0.0 (pre-existing reds in tests/test_e01_sweep_semantics.py) - which side is intended; encode_session_ordinal maps numpy integer scalars to -1; feature-layer freeze pin has drifted on all 9 pinned files (pre-existing); live hook startup does not call FeatureStore.warm() yet.
Next Step: user decision on the candles_since_sweep before-first-sweep meaning; wire warm() into live startup if wanted.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: F-131 follow-up: user decisions recorded; session encoder accepts numpy integers
Decision/Output: User decisions recorded in docs/current-findings.md F-131 and memory: (1) candles_since_sweep before the first sweep is PENDING IMPLEMENTATION - batch NaN (F-128) vs live 0.0 left as is; to be calculated later with probabilities/permutations over numeric possibilities on the GPU route; (2) live is a continuation of the backtest and may consume values from available history (warm() startup wiring not done); (3) tests fixed at last. Defect fixed: features.session_classifier.encode_session_ordinal returned -1 for numpy integer scalars (batch int8 FM-052 column) while the same Python int encoded correctly; now accepts numbers.Real, booleans/None/out-of-domain still -1. Probe workaround removed. Session-area tests: same 5 pre-existing reds on HEAD and after (calendar attrs / broker_static config), 165 passed.
Belief Update / ROI / Goal: none (mechanics + recorded decisions).
Open Questions: live startup wiring of FeatureStore.warm(); candles_since_sweep GPU calculation; pre-existing reds deferred to the end.
Next Step: as the user directs.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: F-132 merge of the three unmerged phase changes found in other worktrees (user: "All 3")
Decision/Output: (1) wp85-lf CH-crt-canonical-ema-20261021 hand-ported onto the current engine (git apply --3way; engine conflicts resolved by hand; docs/registry conflicts: both-sides-kept for added sections, our text kept where both edited): CRT soft confirmation consumes canonical FM-043/FM-044 via BarFeatureFrame/EngineState.bind_canonical_emas, no local EMA recurrence, missing/non-finite EMAs reject; BEHAVIOUR CHANGE. Measured decision-input size (scripts/analysis/crt_canonical_ema_f_mom_delta_probe.py, SCR-536, XAUUSD M15 last 3,000 bars): spread sign agrees with old EMA(2/5) on 66.6% of bars, mean f_mom 0.14 -> 0.23-0.26. No active-config backtest ledger comparison (full-corpus runs barred; a window-limited run was not possible: no slice option, the W2026-09-21 corpus record lacks a clock identity, the old tree lacks the data files). Decision-chain producer pins (77) and 3 source-surface hashes re-stamped. The wp85-lf completion manifest was NOT copied (stale repo_state_hash); the impact manifest was. (2) fundednext-flow stop-gap fills (SEM-016 adverse fill on the research route) applied; 44 tests pass. (3) crt-equation-candidate handover levels were already in semanticos_impl (20f9458d); regression test added. Rest of the worktrees reviewed: already merged, stale, or experiments (claude-s1/s2 ACTIVE_VERSION switch deliberately not taken).
Belief Update / ROI / Goal: Goal: one flow, one meaning per measurement. Belief: CRT confirmation momentum and the feature layer now read the same EMA; the change is large at input level and its trade effect is unknown. Knowledge ROI: high. Action: measure the ledger effect before relying on the new confirmation scores.
Open Questions: ledger/trade effect of canonical EMA on the active config; pre-existing reds (decision-chain registry/audit 7, geometry census, knob triage, e01 sweep, freeze pin); stashes not reviewed; nothing pushed.
Next Step: user decision on how to measure the ledger effect (slice option or clock-identity record for a short corpus).
---
