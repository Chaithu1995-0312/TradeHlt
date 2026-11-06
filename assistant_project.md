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
Date: 2026-11-04 17:18 IST
Topic: Confirm TP1 elimination
Decision/Output: Confirmed active config disables TP1 partials and require_tp2_final rejects enabling them. TP1 weight is zero for the net-target check. Reported a remaining direct-MT5 hook branch that still selects take_profit_1; no implementation changed.
Belief Update / ROI / Goal: TP2-only policy is explicit; retained fields and stale callers must not be described as active TP1 partial behavior.
Open Questions: Direct-MT5 hook target selection remains inconsistent with TP2-only policy.
Next Step: Correct account-monitor wording and address the hook discrepancy in the appropriate change scope.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 17:16 IST
Topic: Explain account-monitor sizing and budgets
Decision/Output: Inspected backtest, live-hint and Ultron sizing calls; clarified cost placement and confirmed active account C investment ₹50,400 and fixed stop budget ₹7,560. No trading code or HTML changed.
Belief Update / ROI / Goal: Shared sizing requires matching effective inputs; different cost placement alone does not imply different lots.
Open Questions: No individual trade was supplied for a numerical comparison.
Next Step: Use explicit input comparisons when investigating a lot-size difference.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 15:32 IST
Topic: Discuss shared Markdown viewer
Decision/Output: Proposed a shared reader with rendered Markdown, source view and preserved relative navigation; compared static HTML replicas with a local server reading original files. No viewer implemented.
Belief Update / ROI / Goal: Keep Markdown authoritative and reuse one rendering interface.
Open Questions: Preserve file:// operation or use a local server for fresh reads.
Next Step: Agree on the viewer approach before implementation.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 15:30 IST
Topic: Route links between research pages (fix "no link to the next page")
Decision/Output: Added one navigation strip (between `<!-- research-nav:start/end -->` markers) at the top of 25 HtmlArtifacts pages: links to the start pages (Flow atlas, Review hub, Alignment desk, All research pages) plus previous / next for each of the four reading routes the page is on; the last page of a route links back to the research navigation page. research_ui_navigation.html (Codex-owned) and the three older atlas copies not touched. Re-check over real hrefs: 22 route steps, 0 without a link to the next page; 0 pages without a start-page link; 0 broken strip links; re-run is idempotent; review_ledger.extract_atlas_reviews still parses the canonical atlas. Browser-checked resolver, alignment desk, traced chart; fm_schema_group_audit not opened in the pane (static check only). Script: session scratchpad add_route_nav.py (not in repo).
Belief Update / ROI / Goal: none (navigation mechanics only).
Open Questions: The navigation page's embedded link data is a snapshot, so its route cards still say "no link to the next page" until Codex refreshes it. If Codex regenerates alignment_tracker.html wholesale, the strip there is lost. Broken links (atlas index, accountmonitor), shared chart titles and other-checkout links remain open.
Next Step: User decides whether to commit; Codex refreshes the navigation page data.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 15:23 IST
Topic: Account monitor LLM workflow
Decision/Output: Refreshed account-policy snapshot and source links; added field tracing, evidence notes and prompt/JSON handoff. 76 targeted tests and desktop/mobile interaction checks passed.
Belief Update / ROI / Goal: AccountRules resolves the selected-account budget; historical flat config values are insufficient evidence.
Open Questions: None for this UI update.
Next Step: Use the account monitor to trace a specific trade or field.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 13:38 IST
Topic: Code-aware LLM research navigation
Decision/Output: Polished research_ui_navigation.html with four guided routes, source links, saved notes and prompt/JSON handoff; browser checks and construction validation passed.
Belief Update / ROI / Goal: HTML provides context; source and run checks establish evidence.
Open Questions: None.
Next Step: Use the workspace for the next investigation.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 13:26 IST
Topic: HTML data loading
Decision/Output: Inspected HtmlArtifacts: embedded snapshots; tracker adds browser storage and JSON import/export; no automatic JSON/JSONL fetch detected.
Belief Update / ROI / Goal: Refreshing a page does not refresh its source evidence.
Open Questions: None.
Next Step: No implementation requested.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 13:20 IST
Topic: CRT rule decisions (AL-01..AL-05) + divergence tree artifact
Decision/Output: User picks: sweep = keep frozen-range reclaim and level-used-once as named profiles (AL-04); allow sweep+displacement on one candle (AL-03); retest stays at swept edge, setup fails only beyond the sweep wick extreme (AL-01); entry at confirmation-candle close, unchanged (AL-05). Built HtmlArtifacts/crt_rule_divergence_tree.html (published private, claude.ai/artifact/YSzxrwCV52e29zZFMQoNFH). alignment_tracker.html not touched (another session's uncommitted WIP). No code/config changes.
Belief Update / ROI / Goal: Goal: freeze the reference rules so a per-bar match rate can be measured. Belief: today's edge zone + 50% reset is self-contradictory; the picked cancel line removes the overlap. Action: close the open follow-ups before writing any code.
Open Questions: AL-02 run-away during confirmation; default sweep profile; same-candle step limit; close vs wick-touch cancel trigger; premium/discount zone gate vs edge zone.
Next Step: User answers the four follow-ups; then record the rules and measure expected vs engine state on a slice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 13:15 IST
Topic: Review 16:15 LONG episode
Decision/Output: Added chart and evidence: two failed displacement candidates, then 17:00 clock reset at age 3; no eligible entry. Tracker has ten reviewed cases; 8 July 03:30 SHORT queued. No runtime changes.
Belief Update / ROI / Goal: Frozen-range reclaim is not a fresh low; ATR is fully available. Keep that semantic distinction in AL-04.
Open Questions: Existing sweep meaning, native clock and consumer proof remain open.
Next Step: Review queued 8 July 03:30 UTC SHORT episode.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 12:44 IST
Topic: Review 13:30 SHORT episode
Decision/Output: Added candle chart and equations to the alignment tracker: 13:45 displacement, 14:00 expansion, four failed retests, 15:15 extension reset; no entry. Nine cases reviewed; 16:15 LONG queued. No runtime changes.
Belief Update / ROI / Goal: At the four candidate ATRs, retest requires close >= 4170.3525 while same-clock reset begins at 4168.16; AL-01 now tracks this empty intersection.
Open Questions: Retest/reset meaning and existing source/consumer proof remain open.
Next Step: Review queued 16:15 LONG episode.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 03:01 IST
Topic: Build the persistent HTML alignment tracker
Decision/Output: Created HtmlArtifacts/alignment_tracker.html with 7 listed cases, 10 findings, 5 design decisions and 8 trial results. Added evidence links, workflow notes/status, activity history, browser persistence and HTML/JSON export/import. Companion data and update instructions saved. No trading runtime changes by this task.
Belief Update / ROI / Goal: Goal: keep alignment review understandable and continuous. Action: separate recorded behavior, intended meaning and entry evidence; retain baseline facts while tracking review decisions.
Open Questions: Existing sweep, reset/retest and entry design decisions remain open; tracker updates are explicit, not an automatic code or MT5 monitor.
Next Step: Use this tracker for subsequent reviews, starting with the queued 05:15 episode.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 02:42 IST
Topic: Clarify overall chart alignment percentage
Decision/Output: Clarified that overall match coverage has not been measured; certified was overly formal wording. Reviewed-case conformance and unresolved design meanings do not establish a whole-system percentage.
Belief Update / ROI / Goal: Goal: report understandable evidence. Action: distinguish measured case results from overall validation coverage.
Open Questions: Overall evaluation set and intended rule contracts remain to be defined.
Next Step: Agree the rule definitions and evaluation set before calculating an overall percentage.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 02:38 IST
Topic: Record chart/code alignment findings and limits
Decision/Output: Created docs/research/chart_code_alignment_findings_20261104.md with traced findings, eight-trial outcomes, unresolved strategy choices and maximum defensible alignment scope. Documentation only.
Belief Update / ROI / Goal: Goal: agree semantic contracts before implementation. Action: target exact deterministic bar/state agreement while separating entry eligibility, execution evidence and profitability.
Open Questions: Sweep reference, same-bar sequencing, reset/retest precedence and entry timing remain unresolved; no global alignment percentage is certified.
Next Step: Review the documented decisions before code changes.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 02:30 IST
Topic: Continue candles through next LONG sweep and review expected entry
Decision/Output: Traced 01:30 RANGE to SWEEP LONG through the 05:00 clock reset. All 13 subsequent displacement candidates fail; no confirmation entry exists. Extended the chart to 05:15, captured it and updated the atlas with equations and code review. No runtime or production changes.
Belief Update / ROI / Goal: Goal: locate a design-valid entry. Action: distinguish frozen-range reclaim, same-bar displacement counterfactual and actual consuming state transitions; leave entry/SL/TP unavailable when the lifecycle is incomplete.
Open Questions: Whether same-bar sweep/displacement and frozen-range reclaim match intended market semantics; source-clock and global certification remain open.
Next Step: Trace the new 05:15 LONG sweep episode and its entry gates.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 02:05 IST
Topic: Committed the ungoverned half of the engine batch (user: "Yes, commit it")
Decision/Output: d0527f32 — 242 files (src/config_layer, core, strategies, runtime, engines, live, uat, charts, bitnet, identity; configs/production + data_provenance + research; tests incl. tests/flow_review; registered scripts; tools/equation_map; this log). Split by the hook's own GOVERNED_PREFIXES/GOVERNED_FILES, so the floor did not run. Still deferred: 51 governed paths (src/features 26, src/research 11, configs/formulas 5, scripts/analysis 3, tests/governance 3, src/semantics, test_script_registry.py, seed_script_registry.py) plus active_models.yaml and docs/governance/current-findings. Other session's two staged tests untouched. 656 paths remain uncommitted (governed work, docs batch, leave-out list, new files from active sessions).
Belief Update / ROI / Goal: none (mechanics).
Open Questions: Committed tests that exercise uncommitted src/features / src/research modules fail from a clean checkout until the governed batch lands.
Next Step: Green the floor (other sessions' reds), then commit the governed engine and docs batches.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 01:55 IST
Topic: Committed the four ungoverned batches (user: "Ungoverned batches only")
Decision/Output: 5291c39c dashboard/control plane (89 files), 7b6e9777 flow review (207), c647635f user investigations (42, results dirs excluded), 70cca199 flow atlas + XAU policy chart (4). Explicit pathspec files + `git commit --only`; no governed path staged, so the floor hook did not run; another session's two staged tests (test_fusion_veto_lifecycle, test_journal_refusal_lifecycle) left staged and untouched. Deferred: engine/features/configs and docs/governance batches (floor red 25F/926P). Floor not re-run: commits do not change the working tree, so the result would equal the baseline.
Belief Update / ROI / Goal: none (mechanics).
Open Questions: 5291c39c's control-plane modules import engine code that is still uncommitted, so that commit does not run from a clean checkout yet.
Next Step: Get the floor green (or a user call), then commit the deferred engine and docs batches.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 01:51 IST
Topic: Correct atlas file link
Decision/Output: Verified the atlas exists. Supplied a fragment-free file link because %23first-transition was interpreted as part of the filename.
Belief Update / ROI / Goal: Goal: open the completed review. Action: use the atlas navigation to select First state transition.
Open Questions: none for file access.
Next Step: Open the atlas and select First state transition.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 01:42 IST
Topic: Governance floor baseline before committing the uncommitted tree
Decision/Output: check_governance_invariants.py --all on the current working tree: 25 failed / 926 passed / 4 skipped (15m20s). Reds: crt_position_mapping x4, fm_review_ledger, representation_registry, terminal_reason_map x2, model_paths_literals x3, script_registry x2 (unregistered paths), semantics execution/absence/plan/validator x7, timeframe_guards x2, aggregation_authority, resolver_htf_window_alignment x2. Consequence: the pre-commit hook runs this floor on any staged governed path, so batches 1/3 (and any batch touching src/features, src/research, docs/governance, configs/formulas, scripts/analysis, current-findings) will be blocked. Not fixing unrelated reds mid-commit (skill rule).
Belief Update / ROI / Goal: none (mechanics).
Open Questions: Defer governed batches, or commit with --no-verify on explicit user say-so?
Next Step: User decides timing and how to handle the red floor.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 01:40 IST
Topic: Candle-chart adjudication and bounded reset/retest tuning
Decision/Output: Reused the XAU chart template, captured original and 75% research sequences, and completed eight shadow trials on two development windows. The 75% reset admits the traced retest; extension reset prevents entry. Published all results; no profitable policy certified or production config changed.
Belief Update / ROI / Goal: Goal: align equation, states and executable entries. Action: distinguish geometry from confirmation/fill and report every trial after costs; do not book an earlier hypothetical entry as profit.
Open Questions: Reset precedence during confirmation, pullback range-position meaning, source-history evidence and unseen validation remain open. Existing repository check failures remain.
Next Step: Resolve the documented entry and invalidation contracts before further tuning or promotion.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 01:25 IST
Topic: Commit-batch plan for the uncommitted tree (user: "commit the codebase")
Decision/Output: Surveyed 1,235 uncommitted paths (245 modified, 2 staged by another session, ~990 untracked; 107 MB). Proposed 6 batches (code+configs+tests / dashboard / docs+governance / flow_review / userinvestigation / atlas HTML) plus an exclude list (.playwright-mcp, .codex-remote-attachments, outbox .log/.out, HtmlArtifacts pre-* backups, root scratch scripts, userinvestigation results csv/parquet). Secret scan of untracked files: no real secrets (hits are semantic "token" fields / synthetic fixtures). Nothing staged or committed yet; awaiting approval. At least two other sessions were writing at survey time (crt_engine_v2.py 00:52, system_flow_atlas 01:17).
Belief Update / ROI / Goal: none (mechanics).
Open Questions: Commit now (snapshotting live sessions' in-progress files) or wait; include .mcp.json / Sujan Equation.md / settings.local.json?
Next Step: User approves the batch plan; then stage explicit paths per batch and re-run the floor.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 02:35 IST
Topic: EPIC-87 — entry/stop/target by timeframe (M5..W1) under Account C; holdout 2026-07-06..2026-10-06 (user choice A)
Decision/Output: Existing-doc-first: Program 12 + docs/research/multi_timeframe_number_validation_design.md already cover the ladder, grid and drift-adjusted null, so the order was added there as section 7 (DESIGN, unsealed): research-only tool, bar-time record contract, windows (train 2024-05-22..2026-07-05 on a joined M15 corpus; holdout 2026-07-06..2026-10-06, touched by H1 PDL-sweep / H4 lower-wick / Program 12 slice; final confirmation 2027-01-07..03-31 unchanged), Account C admission caps read from config, frozen grid/controls/BH-FDR, risk outputs as information, Claude/Codex split. Ten stories STORY-87.1..87.10 appended to multi_llm/build_queue.jsonl (all pending); test_handoff_state + test_context_pack 10 passed. Nothing run, no code changed.
Belief Update / ROI / Goal: Goal: find a timeframe/entry/stop/target that survives Account C. Belief: the holdout is touched, so a pass is weaker evidence; M5 cannot load until its clock is declared; the route's trial key ignores timeframe today. Knowledge ROI: medium (avoids a duplicate prereg). Action: start with 87.1 (bar-time record) and 87.3 (corpus join).
Open Questions: User approval to start implementation; M5 clock declaration; Codex picking up 87.2/87.6/87.9/87.10.
Next Step: On approval, implement STORY-87.1 and 87.3.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:05 IST
Topic: EPIC-87 STORY-87.3 (joined XAUUSD M15 corpus) + STORY-87.1 (bar-time record, research route) built and tested
Decision/Output: New src/data_ingestion/corpus_join.py (plan_join / write_join / declare_joined_clock / verify_joined; byte-identical overlap or refuse; never overwrites). Joined data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv = 56,215 rows, sha256 878c8942..., overlap 2,208 bars identical, full admission APPROVE(WARN 601 gaps), one clock record added (user-authorized 2026-11-06, holdout A). Windows UTC: train 50,077 bars 2024-05-21 22:00..2026-07-03 16:45; holdout 6,138 bars 2026-07-05 22:00..2026-10-06 16:45. src/research/strategy_execution.py: bar_times() from features.calendar_periods.BAR_MINUTES (W1/MN1 refused); trades carry decision/fill/exit bars + clock, refusals carry their bar, report carries first/last evaluated bar, scanner detail rows carry bars; disagreeing booking refuses the report; scanner_attribution takes timeframe explicitly. Tests: tests/test_corpus_join.py (8), tests/test_bar_time_record.py (6), 3 edits in tests/test_research_execution.py; planted-break 9/9 caught, control passes. Related run 154 passed / 2 pre-existing fails (test_corpus_clock_contract E: recorded_run_evidence.py + mt5_demo.py, committed 11-04; test_dashboard_operations paper daily limit stale after Account C). Docs: docs/implementation_plan/epic87-timeframe-account-c-implementation-2026-11-06.md (new), design doc section 7.2/7.3 updated; STORY-87.1/87.3 -> in_progress. backtest_v2.py untouched (other session's uncommitted edits). Nothing committed.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: the two M15 files agree exactly on their overlap, so one corpus to 2026-10-06 is safe; the route's trades can now be placed in time. Knowledge ROI: medium (infrastructure). Action: next 87.4 (trial key + timeframe) and 87.5 (Account C caps).
Open Questions: M5 clock declaration (user); commit approval; Errno 22 write locks during Codex's coverage run.
Next Step: Floor result, then STORY-87.4 / 87.5 on approval.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:25 IST
Topic: Governance floor after EPIC-87 STORY-87.1/87.3
Decision/Output: check_governance_invariants --all: 1 failed / 971 passed / 4 skipped (17m04s). The one red is the known tests/test_formula_registry.py::test_decision_chain_source_and_alias_floor (wave1 merge aa5e54ed, decision-chain registry needs re-port). No new red from this work; the parent's other 5 reds no longer fail.
Belief Update / ROI / Goal: none (verification).
Open Questions: Commit approval.
Next Step: Await user.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:55 IST
Topic: EPIC-87 STORY-87.4 — one holdout per (instrument, direction, strategy, timeframe); route reads M5 and the joined corpus
Decision/Output: src/control_plane/research_execution.py: trial_key(request, timeframe) (timeframe required, must be in TIMEFRAMES); legacy_trial_key(request) claims (pre-2026-11-06) still refuse every timeframe; _touches() counts only same-timeframe explorations, and a plan with no recorded timeframe counts for every timeframe (all 9 saved plans record M15; 0 holdout claims exist); require_holdout_window recomputes the key from request+source.timeframe and refuses a forged key; TIMEFRAMES = M5/M15/H1/H4/D1 drives the corpus filename pattern and _source_run (W1/MN1 wait for STORY-87.2: no fixed bar width, no W1 corpus). Rule text updated in configs/research/hypothesis_research_policy.json comments, ui_kits/crt_dashboard dashboard.js + researchRecords.jsx help text and README (values unchanged). Tests: +7 in tests/test_research_execution.py (39 pass), incl. a real-data check that the joined corpus lists 2024-05-21..2026-10-06 and corpus:...@2026-07-05..2026-10-06 resolves to 2026-07-05 22:00..2026-10-06 16:45 UTC. Planted breaks 6/6 caught in memory, control passes. Related: 69 passed / 1 known stale (paper daily limit); test_equation_chain 6 passed. Docs: implementation doc section 2.3 + tests + commits; design doc 7.2 note. STORY-87.4 -> done.
Belief Update / ROI / Goal: Goal: honest one-shot holdouts per timeframe. Belief: before this, one holdout on M15 would have spent the strategy on every timeframe; now each timeframe is its own trial and old claims stay spent. Knowledge ROI: medium. Action: next STORY-87.5 (Account C daily-loss / open-risk caps).
Open Questions: Commit approval; M5 clock declaration.
Next Step: Floor result; commit on approval.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 04:15 IST
Topic: Governance floor after STORY-87.4
Decision/Output: check_governance_invariants --all: 2 failed. (1) known test_decision_chain_source_and_alias_floor (wave1 merge). (2) test_session_log_entry_count_is_bounded: the shared working copy of assistant_project.md holds 32 entries (cap 30) because other sessions' uncommitted entries sit there too; HEAD holds 24, so a commit of HEAD + this session's STORY-87.4 entry holds 25 and passes. Not rotated: rotation would move other sessions' uncommitted entries into the archive.
Belief Update / ROI / Goal: none (verification).
Open Questions: Commit approval for STORY-87.4.
Next Step: Await user.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 02:35 IST
Topic: EPIC-87 — entry/stop/target by timeframe (M5..W1) under Account C; holdout 2026-07-06..2026-10-06 (user choice A)
Decision/Output: Existing-doc-first: Program 12 + docs/research/multi_timeframe_number_validation_design.md already cover the ladder, grid and drift-adjusted null, so the order was added there as section 7 (DESIGN, unsealed): research-only tool, bar-time record contract, windows (train 2024-05-22..2026-07-05 on a joined M15 corpus; holdout 2026-07-06..2026-10-06, touched by H1 PDL-sweep / H4 lower-wick / Program 12 slice; final confirmation 2027-01-07..03-31 unchanged), Account C admission caps read from config, frozen grid/controls/BH-FDR, risk outputs as information, Claude/Codex split. Ten stories STORY-87.1..87.10 appended to multi_llm/build_queue.jsonl (all pending); test_handoff_state + test_context_pack 10 passed. Nothing run, no code changed.
Belief Update / ROI / Goal: Goal: find a timeframe/entry/stop/target that survives Account C. Belief: the holdout is touched, so a pass is weaker evidence; M5 cannot load until its clock is declared; the route's trial key ignores timeframe today. Knowledge ROI: medium (avoids a duplicate prereg). Action: start with 87.1 (bar-time record) and 87.3 (corpus join).
Open Questions: User approval to start implementation; M5 clock declaration; Codex picking up 87.2/87.6/87.9/87.10.
Next Step: On approval, implement STORY-87.1 and 87.3.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:05 IST
Topic: EPIC-87 STORY-87.3 (joined XAUUSD M15 corpus) + STORY-87.1 (bar-time record, research route) built and tested
Decision/Output: New src/data_ingestion/corpus_join.py (plan_join / write_join / declare_joined_clock / verify_joined; byte-identical overlap or refuse; never overwrites). Joined data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv = 56,215 rows, sha256 878c8942..., overlap 2,208 bars identical, full admission APPROVE(WARN 601 gaps), one clock record added (user-authorized 2026-11-06, holdout A). Windows UTC: train 50,077 bars 2024-05-21 22:00..2026-07-03 16:45; holdout 6,138 bars 2026-07-05 22:00..2026-10-06 16:45. src/research/strategy_execution.py: bar_times() from features.calendar_periods.BAR_MINUTES (W1/MN1 refused); trades carry decision/fill/exit bars + clock, refusals carry their bar, report carries first/last evaluated bar, scanner detail rows carry bars; disagreeing booking refuses the report; scanner_attribution takes timeframe explicitly. Tests: tests/test_corpus_join.py (8), tests/test_bar_time_record.py (6), 3 edits in tests/test_research_execution.py; planted-break 9/9 caught, control passes. Related run 154 passed / 2 pre-existing fails (test_corpus_clock_contract E: recorded_run_evidence.py + mt5_demo.py, committed 11-04; test_dashboard_operations paper daily limit stale after Account C). Docs: docs/implementation_plan/epic87-timeframe-account-c-implementation-2026-11-06.md (new), design doc section 7.2/7.3 updated; STORY-87.1/87.3 -> in_progress. backtest_v2.py untouched (other session's uncommitted edits). Nothing committed.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: the two M15 files agree exactly on their overlap, so one corpus to 2026-10-06 is safe; the route's trades can now be placed in time. Knowledge ROI: medium (infrastructure). Action: next 87.4 (trial key + timeframe) and 87.5 (Account C caps).
Open Questions: M5 clock declaration (user); commit approval; Errno 22 write locks during Codex's coverage run.
Next Step: Floor result, then STORY-87.4 / 87.5 on approval.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:55 IST
Topic: EPIC-87 STORY-87.4 — one holdout per (instrument, direction, strategy, timeframe); route reads M5 and the joined corpus
Decision/Output: src/control_plane/research_execution.py: trial_key(request, timeframe) (timeframe required, must be in TIMEFRAMES); legacy_trial_key(request) claims (pre-2026-11-06) still refuse every timeframe; _touches() counts only same-timeframe explorations, and a plan with no recorded timeframe counts for every timeframe (all 9 saved plans record M15; 0 holdout claims exist); require_holdout_window recomputes the key from request+source.timeframe and refuses a forged key; TIMEFRAMES = M5/M15/H1/H4/D1 drives the corpus filename pattern and _source_run (W1/MN1 wait for STORY-87.2: no fixed bar width, no W1 corpus). Rule text updated in configs/research/hypothesis_research_policy.json comments, ui_kits/crt_dashboard dashboard.js + researchRecords.jsx help text and README (values unchanged). Tests: +7 in tests/test_research_execution.py (39 pass), incl. a real-data check that the joined corpus lists 2024-05-21..2026-10-06 and corpus:...@2026-07-05..2026-10-06 resolves to 2026-07-05 22:00..2026-10-06 16:45 UTC. Planted breaks 6/6 caught in memory, control passes. Related: 69 passed / 1 known stale (paper daily limit); test_equation_chain 6 passed. Docs: implementation doc section 2.3 + tests + commits; design doc 7.2 note. STORY-87.4 -> done.
Belief Update / ROI / Goal: Goal: honest one-shot holdouts per timeframe. Belief: before this, one holdout on M15 would have spent the strategy on every timeframe; now each timeframe is its own trial and old claims stay spent. Knowledge ROI: medium. Action: next STORY-87.5 (Account C daily-loss / open-risk caps).
Open Questions: Commit approval; M5 clock declaration.
Next Step: Floor result; commit on approval.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 14:40 IST
Topic: EPIC-87 build to the sealing gate — Account C caps (87.5), timeframe projections (87.2), evidence rows + risk summary (87.6/87.9), pre-registration draft (87.7); user ended parallel sessions
Decision/Output: (1) 87.5: strategy_execution.account_gate refuses a trade when booked same-UTC-day pre-tax losses >= max_daily_loss_pct (UltronRiskGate check 4 semantics) or open risk + trade risk > max_portfolio_risk_pct (check 5); limits read through AccountRules.gate_limit; every attempt stores {daily_loss_pct, open_risk_pct, gate}. MEASURED: a full Account C stop = 1.38% of capital pre-tax, so after 3 stops (4.14% < 4.5%) the gate admits a 4th and the day ends at 5.52% (> FundedNext 5%, which no code enforces); the config comment's '3 full losses' assumes otherwise. Not changed (UltronRiskGate's own semantics); counted as days_booked_over_cap; decision left to the user. (2) 87.2: first design stored HTF files; registry refused them (FORENSIC, CORPUS_AUTHORITY section 3), 4 clock records reverted, files archived under results/epic87/timeframe_build_rejected_2026-11-06. Now src/research/timeframe_build.py projects in memory with ParentCandleBuilder direct from M15 on the fx_metals calendar, leading+trailing bucket dropped; parity vs MT5 native H4 3093/3093, H1 11826/11826. Window membership by M15 children (label membership dropped the 4h Sunday stub and the whole 6 Jul D1 bar): holdout bars M15 6138 / H1 1534 / H4 400 / D1 66. Route accepts a timeframe; plan records the projection; worker refuses a changed parent. (3) 87.6/87.9: src/research/route_evidence.py writes evidence.jsonl beside each report (null+named never zero) and risk_summary() (information only). (4) docs/research/preregistration-epic87-timeframe-account-c.md DRAFT, unsealed; blockers B1 controls (new STORY-87.11), B2 advance rule/K, B3 M5 clock, B4 overshoot decision. Tests: +5 account limits, +8 timeframe build, +8 route projection, +8 evidence; related set 137 passed / 1 known stale (paper daily limit). Planted breaks: 5+6+3+2+7+12 caught; 3 survivors found and fixed (worker label window, flat trade as loss, evidence hook for scanner). Docs: implementation doc sections 2.4-2.6, design doc 7.7; queue 87.5 done, 87.2/87.6/87.7/87.9/87.10 in_progress, 87.11 added. Nothing committed; no measurement run; no holdout spent.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: the gate lets Account C's day overshoot the prop firm's 5% by one full stop (information that changes how the results must be read); label-based window membership silently loses the first trading day of any projected holdout. Knowledge ROI: high (both were invisible until measured on real bars). Action: user decisions B2-B4, then controls (87.11), then seal.
Open Questions: advance rule and K; whether the gate should look at the next trade's loss; M5 clock; build the controls first.
Next Step: Floor result; commit on approval; STORY-87.11.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 15:00 IST
Topic: EPIC-87 decisions applied — next-trade-loss look-ahead (87.5), matched controls (87.11), advance rule and M5 recorded
Decision/Output: User answered the sealing questions: advance rule accepted with up to 5 cells ("Almost 5 cells acceptable"), gate should look at the next trade's possible loss, M5/data bounded by what the MT5 terminal shared, "Build". (1) strategy_execution.account_gate gains a study-only look-ahead (make_journal(..., next_trade_loss_lookahead=True), passed only by execute_request): refuse when booked same-UTC-day loss + trade_risk_pct (1.5% budget) > max_daily_loss_pct, reason next_trade_loss_limit; Account C now admits at most 3 stops/day (4.14%). UltronRiskGate, paper/equation callers and active config untouched; each attempt stores potential_loss_pct; risk summary counts the new reason. (2) src/research/route_controls.py (STORY-87.11) reuses Program 12 timeframe_ladder.controls: random-entry 100 seeds 20261005+i + every-bar same-side, passive close-to-close R, confined to the evaluated window; report['controls'] plus a controls row in evidence.jsonl and the risk summary; NO_TRADES/UNAVAILABLE named, never zero. (3) Measured: XAUUSD M5 file = 2025-10-06..2026-07-02 (52,198 rows), ends before the holdout and has no clock_id, so M5 stays out; my reading of "sharing past x months" is UNVERIFIED and recorded as such (pre-registration section 10). Tests: +3 look-ahead, +11 controls, evidence/projection tests adjusted; related set 101+ passed. Planted breaks (no-op control rows not counted; CORRECTED: an earlier draft of this line counted them and said 12 control tests): gate 9 (8 caught by the unit tests, the worker flag caught by the projection test after the first source-inspection test proved blind), controls 11 (p95 survivor fixed with a band test), evidence 8 (all caught across the two files). Docs: pre-registration sections 5-10, implementation doc 2.4/2.7/tables, queue 87.11 in_progress, 87.5 done. Nothing committed, nothing sealed, no measurement run, no holdout spent.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: a single-line source-inspection test is invisible to in-memory mutation, so a wiring flag needs a behavioural assertion; the look-ahead budget (1.5%) bounds stops except across gaps. Knowledge ROI: medium-high (closes B1/B2/B4, narrows B3). Action: user reviews the controls-gating proposal, then seal and run exploration slices.
Open Questions: does "sharing past x months" mean what section 10 says; how controls gate a PASS (percentile > 95 and beat every-bar); commit approval and hook skip.
Next Step: user review of section 7 proposal, then B5 (contract id, frozen hash) and sealing.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-06 16:05 IST
Topic: EPIC-87 answers recorded (controls gating accepted, MT5 data constraint confirmed) and commit approved; tracker artifact published
Decision/Output: User answered: (1) yes - a holdout PASS counts as rung-1 information only if the cell's percentile among the 100 random-entry means is > 95 AND its mean net R exceeds the every-bar same-side mean (pre-registration section 7; blocker B1 closed). (2) "x months means mt5 terminal will share values of coins data for x months": the terminal serves a limited number of past months per instrument, so that history is the hard limit; x is not stated and stays UNKNOWN (measured: XAUUSD M5 ~9 months, joined M15 ~29 months); nothing fetched or extrapolated; section 10 CONFIRMED. (3) commit approved with the hook skipped. Also published the EPIC-87 Audit Tracker artifact (source HtmlArtifacts/epic87_tracker.html; slug b2864f94-da86-4c13-9e79-6020abb1456f) and CORRECTED counts I had overstated: controls tests 11 not 12; planted breaks exclude no-op control rows (controls 11, evidence 8, gate 9). Not sealed: contract id and frozen hash (B5) and the user's go-ahead remain. No measurement run, no holdout spent.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: all four pre-registration blockers except B5 are closed; the data bound is the terminal's history, not a number we know. Knowledge ROI: medium (unblocks sealing). Action: commit, then B5 and seal on the user's go-ahead.
Open Questions: seal now (assign MC id and freeze hash)? the value of x.
Next Step: commit; seal on approval; then exploration slices (87.8).
---
