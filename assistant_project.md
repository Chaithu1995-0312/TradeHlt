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
Date: 2026-11-19T22:36:24+05:30
Topic: Review conditional Claude harness behavior
Decision/Output: Review complete; four risks recorded in indexed HTML artifact: authority conflict, broad trigger lookups, missing role links and absent live read-trace evidence. 68 tests passed; bounded-session-log check failed (58 entries observed). Core links 59/59 resolve; detail links have four missing targets. Harness instructions left unchanged.
Belief Update / ROI / Goal: Goal: reliable minimal-context behavior. Structural validity is established in checked areas; actual conditional-loading behavior remains unverified.
Open Questions: Reconcile documented conflicts and perform live scenario/read-trace evaluation.
Next Step: Apply focused harness/document repairs, then measure actual Claude behavior.
---
📝 SESSION LOG ENTRY
Date: 2026-11-19 IST
Topic: Codex test baseline continued: all folders except flow_review measured; failures recorded
Decision/Output: Reviewed 164 files in the 30 remaining test folders; 143 run with coverage in 4 parallel groups: 1,642 passed, 36 failed, 3 skipped (one is an expected failure), 1 collection error (tests/inout/test_inout-1.py imports missing inout.config). Slow list (own profile): test_representation_registry, test_metrics_oracle_parity, test_reference_interpreter_e2e, plus earlier test_replay_determinism and test_structural_profiles; 20 more held back by the static review. Every failure from the Claude-run batches is recorded, not repaired, in baseline-failures.jsonl (Codex folder; 364 rows total, 36 + 1 collection error from this batch). Merged coverage 55,225/178,836 statements (30.88%), 14,331/57,118 branches. Tracker updated (backup progress.json.before-claude-rest). Static review missed one heavy file because its data path is built in parts.
Belief Update / ROI / Goal: Goal: know what existing tests cover before writing new ones. Belief: existing tests exercise about 31 percent of statements; failures cluster in a few stale fixtures and sealed-source bindings. Knowledge ROI: medium. Action: flow_review and the slow/held files are the remaining measurement; repairs need separate authorization.
Open Questions: repair the stale S1-S9 lot-size stubs; plan flow_review (404 files, shared replay setup); commit Codex's uncommitted work.
Next Step: user decides.
---
📝 SESSION LOG ENTRY
Date: 2026-11-19
Topic: Repaired 108 stale `_get_lot_size` test stubs (S1-S7, S9 evidence tests)
Decision/Output: 8 tests/strategies files: `lambda _:` -> `lambda *a:` (16 lines; source signature is now `(sl_pips, price)`). Rerun: 195 passed, 4 failed. Ledger: 108 rows REPAIRED. 4 S7 `volatility_ratio` non-finite tests stay open: strict `_x` raises MissingStrategyInput before the NONFINITE guard they expect (needs owner decision, 6.8). Not committed.
Belief Update / ROI / Goal: Goal: trustworthy test baseline. Belief: biggest red group was stub drift, not source defects. Knowledge ROI: high. Action: decide S7 guard vs strict read.
Open Questions: S7 guard-vs-strict-read ruling.
Next Step: commit the 8 files on request; run flow_review baseline.
---
📝 SESSION LOG ENTRY
Date: 2026-11-19
Topic: Study envelope + study registry + test-class timing ledger for research/training/analysis scripts (CH-study-envelope-20261119)
Decision/Output: New `src/research/study/` (config, sources, envelope, registry, test_timing) + `configs/research/study_envelope.json` (max_window_months 3, strict keys). One `--source` spec: `corpus:<path>@A..B` (clock-reviewed, corpus_store SSOT, <=3 months) or `synthetic:seed,bars`; one run folder + `study_manifest.json` (provenance, artifact sha256, FAILED recorded). Registry `docs/governance/study_registry.json` (369 scripts, W1-W10, SITS ids) via `scripts/analysis/research_workflow_census.py`; timing ledger `docs/reference/test-class-timings.json` via `scripts/maintenance/record_test_timings.py` (both SITS-registered). Migrated `build_zone_census.py` (new `map_frame`) and `set2_consumer_scale_probe.py`. Earlier this turn chain: fixture repairs (GD004 NaN contract per owner, calendar, planner, resolver, builder, 48->79 pins), ledger 356/745 repaired, inventory workbooks regenerated, research workflow coverage plan written. 62 new tests pass; 2 migrated-script classes slow (14-15 s).
Belief Update / ROI / Goal: Goal: research that is reproducible and testable. Belief: script duplication is exhausted (~520 lines); the divergence is in loading/output/provenance (66/143 via corpus_store, 79 results dirs, 37% stamped) — the envelope fixes that class. Knowledge ROI: high. Action: migrate scripts onto the envelope family by family; tests synthetic only; research windows <=3 months.
Open Questions: 8 CONTINUATION/e01/resolver behaviour rulings; bare-atr certification tests; commit with --no-verify needs user OK; completion manifest BLOCKED by other sessions' undeclared production-config changes.
Next Step: migrate the next script family onto the envelope (W4 backtest probes) and start P1 route tests.
---
📝 SESSION LOG ENTRY
Date: 2026-11-19 (IST)
Topic: Claude task lookup and HTML reporting harness
Decision/Output: Added conditional task lookups, vocabulary/equation synchronization and indexed HTML task reporting to CLAUDE.md. Published HtmlArtifacts/claude_task_lookups_20261119.html. Bootloader checks: 46 passed. Documentation floor: 15 passed, 2 unrelated failures. Repository completion BLOCKED by existing shared-tree changes and documentation debt.
Belief Update / ROI / Goal: Goal: reduce unnecessary context reads while preserving traceable implementation status. Blanket model/source reads replaced by task routing; token savings unmeasured.
Open Questions: Remaining long inline doctrine extraction is a separate follow-up. Untracked finding evidence and stale entry-exit citation belong to existing work.
Next Step: Resolve owning-task blockers before claiming repository completion.
---
📝 SESSION LOG ENTRY
Date: 2026-11-19 (IST)
Topic: Static context-load audit after harness routing update
Decision/Output: CLAUDE.md is 96,275 Unicode characters / 1,172 lines, approximately 24,069 tokens at characters/4. With one full memory doc: governance 25,346; features 26,357; runtime 28,172. Model registry adds about 24,836; full session log about 27,391. Updated indexed task HTML artifact.
Belief Update / ROI / Goal: Goal: minimize startup context. Conditional companion routing helps, but the large inline bootloader remains; actual model token counts and runtime loads are unmeasured.
Open Questions: Detailed doctrine extraction and downstream reading-order audit remain unimplemented.
Next Step: Extract long inline material into owning documents while retaining mandatory core and checked lookups.
---
📝 SESSION LOG ENTRY
Date: 2026-11-19
Topic: Committed study envelope + test repairs + Codex relocation wave; fixed governance blockers (citation, untracked evidence path)
Decision/Output: Commits d5f5c505 (study envelope, registry, timing ledger), a963b9ca (root-baseline test repairs incl. GD-004 NaN contract per owner), 3edfd52f (Codex's 123-file test relocation wave + regenerated inventory workbooks; 266 tests pass). All --no-verify, user-authorised (floor blocked by session-log cap). Fixed: F-067/F-132 untracked evidence path (committed the relocated test), entry-exit-map.md engine_runner citation 640 -> 678 (EngineRunner.run moved). Not fixed (owner decision, TruthConflict): 23 kernel->research imports (core/semantics/runtime import research.costs/oracle/measurement) vs test_kernel_does_not_import_research. Completion manifest CH-study-envelope-20261119 stays BLOCKED: 8 undeclared governed files from other sessions (4 new production configs, MC-CTXATTR instance, run_candidate_comparison.py, crt_entry_margin.py, crt_transition_timing.py).
Belief Update / ROI / Goal: Goal: green, committed research framework. Belief: remaining reds are decisions (boundary, CONTINUATION intent, e01 configs, resolver slots, bare atr) not mechanical defects. Knowledge ROI: high. Action: user rulings, then migrate next script family.
Open Questions: Kernel->research boundary (move costs/walk authority to a kernel-side package, or ratchet?); the 5 behaviour rulings in FAILING-TESTS.md.
Next Step: user rulings; migrate W4 backtest probes onto the envelope.
---
📝 SESSION LOG ENTRY
Date: 2026-11-19 (IST)
Topic: Extract Claude procedures into conditional detail lookups
Decision/Output: Reduced CLAUDE.md from 24,069 to 8854 estimated tokens (63.2%). Preserved extracted instructions in docs/reference/claude-operating-details.md; verified original section hashes after reversing link rebasing. Updated HTML artifact and index. Tests: 51 passed, one existing session-log size failure; current documentation check details in completion manifest.
Belief Update / ROI / Goal: Goal: minimize startup context without losing task obligations. File-size reduction is measured; actual model context loading is not yet observed.
Open Questions: Shared-tree completion and bounded session-log history remain open. Parent harness redesign IN_PROGRESS.
Next Step: Use existing log rotation workflow and measure an actual session's conditional loads.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 01:05 IST
Topic: Test organization P2 — 232 root test modules moved into subsystem folders
Decision/Output: Per docs/implementation_plan/test-organization-implementation-plan-2026-11-17.md P2. Inventory of all 556 root modules (5 agent slices) -> plan: 245 MOVE, 311 RETAIN (221 path cited by a machine-read/governed file, 38 owner folder tests/governance/ = whole-folder GREEN_FLOOR, 30 repo-wide, 22 exact path in GREEN_FLOOR/GOVERNED_FILES). 7 MOVE modules held back because another session had uncommitted edits in them or in a file naming them (test_crt_constructor, test_crt_replay_admission, test_crt_shared_resolver, test_crt_shared_trace, test_crt_strict_founding, test_entry_chain, test_tp1_partial_ledger). Applied: 238 git mv into 31 folders, then 6 put back at the root because another session was committing them at their root paths (test_gen_call_flows, test_crt_canonical_ema, test_crt_transition_timing, test_firm_rules_reward_share, test_gross_r_equation, test_ledger_reward_split); 232 moves committed; 111 __file__ path anchors deepened one level in the moved files; imports of moved modules rewritten to tests.<folder>.<module>; tests/<file>.py path strings rewritten in tests and 28 living docs (CLAUDE.md one line, active_models.yaml, docs/current-findings.md, topics, reference). History not rewritten. Root modules left: 324. Validation: whole-suite collection 12,935 -> 12,935, 0 differences keyed by file name; the 262 touched modules (4,453 tests) before/after: no pass -> fail; 82 fail -> pass, all in CRT replay / entry-chain / fusion-veto / journal / TP1-ledger modules another session edited between the runs. Doc/context/invariant checks 30/30. Migration record has the full old -> new table and rollback.
Belief Update / ROI / Goal: Goal: a test tree where a module's folder names its owner, so selection by subsystem is possible. Belief: a move only stays safe when hidden consumers (GREEN_FLOOR exact paths, governed citations, whole-folder gates) are checked per module; 311 of 556 have such a consumer today. Knowledge ROI: medium. Action: P3 next; the 13 held modules after the other session commits; the 38 governance-owned modules need an owner decision.
Open Questions: should the 38 governance-owned tests join tests/governance/ (adds them to GREEN_FLOOR)? Repoint the 221 machine-read citations so those modules can move?
Next Step: P3 dispositions for tests/Claude/, tests/Grok/, tests/manual/; then P5 closure.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: One walk authority implemented (forward_walk.py) + three walk copies migrated + CLAUDE.md §3.5 lookup
Decision/Output: User approved the recommended design. forward_walk.py: bar loop moved unchanged into _walk; new walk_prices (explicit price levels, returns PriceWalk: outcome, stop_level, exit_price, gapped), level_touches (exit-agnostic first touch of any R level; bar, index, gap, order vs -1R stop), touch_window (bar -> elapsed window), refine_with_prints (exact time from prints, None = unresolved); horizon_excursion is now a view over level_touches. TRS-08 measure_outcome gains optional touch_levels_r -> Outcome.touches (not identity-bearing). Migrated to walk_prices/level_touches: src/replay/timing_reconstructor.py simulate_with_timing, scripts/research/opportunity_scanner.py _simulate, scripts/research/zone_x_o4_gap_study.py first_passage_stop_events; pre-edit copies (== HEAD) in archive/retired_walk_copies_2026-11-18 with MANIFEST.csv rows + ARCHIVE_INDEX entry. DOC_DRIFT fixed: timing_reconstructor docstring claimed the scanner shared it (CORRECTED); stop_policy.py "three unrelated ratchets" -> two. New tests/research/test_level_touches.py (17, incl. AST guard that the three callers use walk_prices). Validation: XAUUSD M15 3,000-bar golden (2024-05-22..2024-07-05) 0 diffs on 29,390 forward_walk outputs (5 modes), 5,878 horizon labels, 5,878 scanner, 5,878 timing, 2,499 ZONE-X events; full corpus 47,275 bars vs archived originals: 94,428 timing + 94,428 scanner + 39,445 ZONE-X stop events, 0 diffs. Floor: 971 passed / 2 failed (archive ledger -> fixed, now green; findings export = another session's uncommitted docs/current-findings.md edit, not touched). 5 tests/replay cluster failures import none of the changed files. Cross-check: level_touches 2R == horizon reached_2r 5,878/5,878; multi_tp_walk TP2 exit bar == first 2R touch 679/933 -- 253 are TP1 and 2R on the same bar (CORRECTED 2026-11-18: "production books TP2 only after the TP1 bar" -> that is the 50%-partial walk; production has been TP2-final since 2026-10-29, partial_tp_breakeven_enabled false on the active config, so the cross-check used the wrong walk), 1 is a float tie (high 2335.15 == entry+2*risk but high-entry < 2*risk). Nothing committed.
Belief Update / ROI / Goal: Goal: research and validation that cannot drift. Belief: the walk logic now has one owner; "time to 2R" is a bar window from OHLC, and the first 2R touch is not the same event as the production TP2 fill. Knowledge ROI: medium. Action: report; user decides the float-tie form and the remaining copies.
Open Questions: excursion vs price comparison at exact ties (changing it moves horizon_excursion labels); TRS-08 contract YAML does not mention `touches`; other private walks not migrated (tools/h4_long_holdout, xau_1009_* scripts, walk_plan_outcome, state_entry/evaluate._walk_synthetic); no print/tick corpus for refine_with_prints.
Next Step: user decision on the open questions; commit when asked.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: Align level_touches with production TP2 fills (TP2-final, stop first, price comparison)
Decision/Output: E-001 correction: the earlier "253 TP1+2R same-bar cases are intended production behaviour" was wrong. Active config v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11 has partial_tp_breakeven_enabled false (user 2026-10-29, require_tp2_final in every config): no TP1 event, original stop, whole position exits at TP2 or the stop; engine stop-first on a shared bar (crt_engine_v2.py _intrabar_trigger_price, update_trade). The cross-check had used multi_tp_walk's default 50% partial. Changes: level_touches compares bar high/low to the level PRICE (the engine's hi >= tp2), compare="excursion" kept only for horizon_excursion and timing_reconstructor so their labels stay bit-identical; LevelTouch.production_fill (touched, no stop on that bar or earlier); forward_walk docstring + CLAUDE.md §3.5 now name production as multi_tp_walk(partial_fraction=0) == walk_prices(tp=TP2), the partial walk as pre-2026-10-29 / research. Earlier log entry marked CORRECTED. Validation, XAUUSD M15 47,275 bars, 94,428 entries (1-ATR-range stop, 2R target, 40 bars): level_touches production_fill bar == multi_tp_walk(partial 0) == walk_prices TP2 fill on 94,428/94,428 (30,567 fills). Slice golden still 0 diffs (forward_walk 29,390, horizon 5,878, scanner, timing, ZONE-X); full-file migrated-copy parity still 0 diffs. Tests 203 passed (20 in test_level_touches incl. the real 2335.15 tie). Archive ledger re-hashed, verify ok. Nothing committed.
Belief Update / ROI / Goal: Goal: time-to-2R research that measures the trade production actually takes. Belief: production TP2 fill bar = first price touch of TP2 with no stop on that bar or before; the 50%-partial walk is history. Knowledge ROI: high (a wrong production model was caught before it entered any finding). Action: report; flag F-088 wording.
Open Questions: F-088 (CLAUDE.md index + current-findings) still describes production as "closes 50% at TP1" -- superseded by the 2026-10-29 decision; changing a finding needs user approval (§6.2). TRS-08 contract YAML does not mention touches. Remaining private walks not migrated.
Next Step: user decision on F-088 wording; commit when asked.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: F-088 updated: production object superseded by the 2026-10-29 TP2-final decision (user-approved)
Decision/Output: docs/current-findings.md F-088: title tagged [PRODUCTION OBJECT SUPERSEDED 2026-10-29], Note gains "CORRECTED 2026-11-18: 50% at TP1 + trailed runner -> production only until 2026-10-29"; evidence = active config partial_tp_breakeven_enabled false, core.position_sizing.require_tp2_final + tests/test_tp2_final_all_configs.py, ExecutionEngine.update_trade / CRTEngine._intrabar_trigger_price, and the 2026-11-18 94,428/94,428 fill-bar agreement (multi_tp_walk partial 0 == walk_prices tp=2R == level_touches production_fill). History kept: pre-2026-10-29 results were on a narrower object than the production of their time; multi_tp_walk with a partial stays the model of that object. Status/Confidence unchanged (VALIDATED/Certain). CLAUDE.md F-088 index row carries the same CORRECTED note. data/findings.jsonl regenerated (134 findings; it now also carries another session's uncommitted current-findings.md edits). tests/research/test_level_touches.py marked intent-to-add (git add -N) so the citation resolves in the git index; no content staged, nothing committed. Floors: test_current_findings + test_findings_export 17 passed. Pre-existing, not mine: test_research_family_registry (F-096..F-135 unbound), test_measurement_contract (MC-CTXATTR-XAUUSD-M15-V1.json, modified by another session, fails schema).
Belief Update / ROI / Goal: Goal: findings that describe the production the account actually trades. Belief: a TP2-target forward_walk / walk_prices result is now production's exit object; the 50%-partial model is history. Knowledge ROI: medium. Action: report.
Open Questions: docs/reference/config-reference.md and docs/topics/execution-planning.md (F-088's naming-trap surfaces) do not mention TP2-final -- DOC_DRIFT, not edited; TRS-08 contract does not mention touches.
Next Step: user decision; commit when asked.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: DOC_DRIFT fixed in F-088's two doc surfaces (user-approved)
Decision/Output: docs/reference/config-reference.md "What this key implies about measurement" rewritten: production is TP2-final (key false since 2026-10-29) = multi_tp_walk(partial_fraction=0) == walk_prices(tp=TP2), fill bar = level_touches production_fill; the partial/half-way object kept as history (F-087 audit wording past tense). docs/topics/execution-planning.md intro rewritten the same way (current object first, history kept), Updated -> 2026-11-18, Discussion entry added. Docs only. tests/test_topic_docs, test_doc_citations, research/test_stop_policy, test_tp2_final_all_configs: 85 passed.
Belief Update / ROI / Goal: none beyond the F-088 entry above (docs synchronised to it).
Open Questions: TRS-08 contract does not mention touches; remaining private walks not migrated; nothing committed.
Next Step: commit when asked.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 IST
Topic: DuckDB MCP server repaired — read-only, no new dependencies
Decision/Output: Discussed whether the codebase needs Sonnet/ChatGPT API calls: no — the binding constraints are data, holdout budget and entry information, not reasoning; an LLM-in-the-loop hypothesis generator multiplies false positives. The useful fix was the broken DuckDB MCP server: the local config launched D:/Tradelatest/venv/Scripts/uvx.exe, which does not exist (no uv, no mcp-server-duckdb installed). Built tools/duckdb_mcp/server.py (stdlib + duckdb, stdio JSON-RPC; tools query / list_views / describe; file opened read_only=True AND every SQL passes utils.duckdb_query._ReadOnlyConnection). Probe: handshake OK, bar_structure 47,275 rows 2024-05-22..2026-05-21, COPY refused, no file written. Local config repointed via `claude mcp add-json` (backup ~/.claude/claude.json.bak-2026-11-18-duckdb); `claude mcp get duckdb` = Connected. corpus.duckdb: 8 of 11 views live; high_acceptance, high_acceptance_candidates, high_acceptance_structural point at missing results/research/high_acceptance/*.parquet.
Belief Update / ROI / Goal: Goal: faster, safer research queries towards an edge. Belief: tools Claude can call beat model APIs embedded in the code. Knowledge ROI: medium. Action: use the duckdb tools from the next session.
Open Questions: regenerate or drop the 3 dead high_acceptance views? tools/duckdb_mcp/ not committed.
Next Step: restart the session to load the server; commit tools/duckdb_mcp/server.py when asked.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18
Topic: Built the ATR-bound candidate comparison (every-bar / structural / soft-confirmation plans) and ran it on the 6,072-bar XAUUSD corpus
Decision/Output: New `src/research/candidate_comparison/` (barrier.py, run.py) + `scripts/research/run_candidate_comparison.py` (SITS-registered) + `tests/research/test_candidate_comparison.py` (13 pass). Run `results/candidate_comparison/XAUUSD_M15_20261117T215840Z`: 11,988 every-bar rows, 188 structural, 14 soft plans; `atr_14_raw` parity vs independent SMA14-of-TR = 0.0; engine rerun reproduced Codex's 2 trades (CRT-0003, CRT-0004, +2.0R each). Gross, diagnostic only. Engine candle.index is offset from corpus rows (matched by timestamp). `build_bar_matrix` is stale vs schema 13.0 (reads `atr`), so not used.
Belief Update / ROI / Goal: Goal: price what the strategy leaves on the table. Belief: soft tier_2 (0.3) is not binding (all 14 plan scores 0.34-0.53), the gates that cut plans are session, decision score 0.55, ultron; plans priced from the retest close lose to the journal's approval-close geometry (CRT-0003 LOSS vs WIN). Knowledge ROI: high. Action: decide whether to reduce the decision threshold (0.55 -> 0.45) as a new config version.
Open Questions: bar-matrix builder fix (other session's schema-13 lane); reduced-threshold rerun needs a new config version.
Next Step: user choice on reduced thresholds.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18
Topic: 0.45 decision-threshold rerun of the candidate comparison (new config version, not promoted)
Decision/Output: New `configs/production/v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_thr45_2026_11.json` = copy of the balance version with `decision_engine.threshold_min/max` 0.55 -> 0.45 (only diff besides version/config_id; config_hash unchanged, outside `params`). Run `results/candidate_comparison/XAUUSD_M15_20261118T054257Z`: identical populations and walks, same 2 trades (CRT-0003/0004, +2.0R gross); the single `low_score` rejection (CRT-0001, final_score 0.5405) now rejects as `weak_setup` (`weak_component > weak_component_threshold` 0.40) instead.
Belief Update / ROI / Goal: Goal: see what a lower decision gate admits. Belief: 0.45 alone admits nothing new on this corpus; the next binding gate is the weak-component check. Knowledge ROI: high. Action: decide whether to also relax `weak_component_threshold` (0.40).
Open Questions: CRT-0001's weak_component value is not logged in the gate values; n=1 so no economic claim.
Next Step: user choice on the weak-component threshold.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18
Topic: Relaxed weak_component_threshold 0.40 -> 0.55 on top of decision threshold 0.45 (new config version, not promoted)
Decision/Output: `weak_component` = 1 - final_score (`engine_runner.py:1083`), so the old 0.40 limit meant final_score >= 0.60, stricter than the 0.55 score gate. New `configs/production/..._balance_thr45_weak55_2026_11.json` (only diff vs thr45: weak_component_threshold 0.4 -> 0.55). Run `results/candidate_comparison/XAUUSD_M15_20261118T055940Z`: 3 trades (was 2): CRT-0001 SHORT 08-28 now admitted and STOPPED -1.0R (net -1.0091); CRT-0003/0004 unchanged +2.0R each. Gross +3.0R / net +2.75R vs baseline +4.0R / +3.76R. Remaining rejections: 8 off-session, 2 regime_range_no_direction, 1 build. Candidate walks unchanged (decision gate does not touch them). Gross, n=3, no economic claim.
Belief Update / ROI / Goal: Goal: see what relaxed gates admit. Belief: the gate chain was hiding an extra 0.60 effective score gate; relaxing it adds one loser here, no new winner; the barrier-from-retest plan price of CRT-0001 (WIN) disagreed with the booked entry (STOPPED). Knowledge ROI: high. Action: stop tuning these two knobs on this corpus; the binding gates are session filter and regime_range_no_direction.
Open Questions: whether to relax regime_range_no_direction / session filter; n too small.
Next Step: user choice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18
Topic: Closed the candidate-comparison coverage gaps; Asia-allowed and all-sessions diagnostic runs
Decision/Output: `candidate_comparison/context.py` + run.py now attach lifecycle (failed stages), decision-bar-close pricing, founding-ATR provenance, EngineRunner decision capture, state path, canonical FM validity, plan_* fields on RETEST rows; 18 tests pass; audit: provenance 14/14, numeric decision score 5/5 of reached plans. Config versions (uncommitted, not promoted): `..._thr45_2026_11` (threshold_min/max 0.45), `..._thr45_weak55_2026_11` (+weak_component_threshold 0.55), `..._thr45_weak55_asia_2026_11` (+asia allowed; same 3 trades, 10-09 01:45 plan refused by inverted_sl_short), `..._thr45_weak55_allsess_2026_11` (all sessions allowed). All-sessions run `XAUUSD_M15_20261118T064716Z`: 6 trades gross +1.72R / net +1.21R (was 3 trades +3.0 / +2.75); original 3 trades keep outcomes; the 3 extra (09-01 -0.31, 10-12 -1.0, 10-28 +0.03) came from session-rejected plans; 4 other session plans refused by ultron regime gate; 12 of 14 plans now reach EngineRunner with real fusion scores 0.54-0.76.
Belief Update / ROI / Goal: Goal: price what rejected plans would do. Belief: decision-score threshold never binds (all real scores >= 0.54); binding gates are session filter, ultron regime gate and the inverted-stop guard; session exclusion removed 3 trades worth -1.28R gross on this corpus. Knowledge ROI: high. Action: stop tuning decision/weak thresholds; any further lever is the regime gate, a protective one.
Open Questions: all numbers gross, n=6, no economic claim; one position at a time means path effects.
Next Step: user decision on regime gate / done.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 IST
Topic: Walk ledger (population tier) built and validated — walk results cached once, stamped, refuse-if-stale
Decision/Output: User chose the population tier first. New src/research/measurement/walk_ledger.py: one row per (priceable bar x long/short) for one geometry (entry = decision close, stop 1R = 1xATR, target 2R, levels 1/1.5/2/3R, horizon 40, gap-modelled stop fill), built ONLY by walk_prices + level_touches. Stamp = corpus sha256 + clock, sha256 of forward_walk.py and of the ledger module (CRLF-normalised), geometry, risk basis (+ pipeline hash and configured ATR period). Pointer manifest per slot; parquet named by full key and kept when superseded; reader raises LedgerStaleError/LedgerAbsentError. Real XAUUSD M15 build (corpus sha 4d73f5ce..., 47,275 bars, first priceable bar 78): 94,392 rows, 7.5 MB, gross R only. Validation: tests/research/test_walk_ledger.py 21 tests (+20 level_touches) pass; pipeline ATR == independent SMA-TR(14) max diff 0; independent naive walk twin 0 disagreements over all 94,392 rows; production TP2-final (multi_tp_walk partial_fraction=0) outcome+fill bar 0 disagreements; forced rebuild identical. Descriptive (gross, not evidence): TP 2R/-1R long 16,106 TP / 30,182 SL / 908 timeout, short 14,433 / 32,054 / 709; mean gross R long +0.0476, short -0.0687; 508 of 58,562 2R-touching rows (0.9%) are same-bar with the stop (OHLC cannot order them); 527 of 62,236 stop exits gapped. Runtime note: a cold build is ~6 min because FeaturePipeline dominates; a cached read is instant. feature_math_lint NEW 0. CLAUDE.md §3.5 gains the lookup row. Not built: thesis tier, holdout-spend gate, MCP views over the ledger, consumer migration.
Belief Update / ROI / Goal: Goal: a thesis's controls and cross-thesis questions become row selections, not re-walks. Belief: the every-bar walk is cheap to store (7.5 MB) and exact (0 disagreements three ways); the cost is the feature pipeline, not the walk. Knowledge ROI: medium. Action: next migrate one consumer (ambiguity census) and mount the ledger in the MCP server; build the holdout gate before any exploration view.
Open Questions: session log is over its 30-entry cap on disk (pre-existing, other sessions); consumers of the ledger not migrated; ledger not committed.
Next Step: commit when asked; then holdout gate + MCP views + first consumer.
---
📝 SESSION LOG ENTRY
Date: 2026-11-18 IST
Topic: Walk ledger extended to H4 (derived projection) — CORRECTED earlier ambiguity expectation
Decision/Output: User asked for the 4-hour ledger. data/mt5/XAUUSD_H4.csv (and H1) are FORENSIC / NOT_ADMITTED: corpus_store.load refuses them (DatasetAdmissionError; H4 = ParentCandleBuilder projection of admitted M15). So walk_ledger gains HtfProjection(parent_m15, rule): H4 candles via the existing research.bar_pipeline.htf.build_htf_frame -> research.resample.resample on the instrument calendar (fx_metals, America/New_York, 17:00 day start) with the pipeline's per-candle atr_14_raw; identity sha256 = parent bytes + rule + calendar + sha of resample.py and htf.py; rows also carry entry_children and decision_at. Real build (parent sha 4d73f5ce...): 3,094 H4 candles (16 M15 rows dropped as the trailing partial bucket), 6,030 rows, 0.53 MB, first priceable bar 78, 36 s. Validation: 24 ledger tests pass (3 new); every M15 row falls in exactly one H4 bucket and 3,094 buckets match an independent aggregation on OHLC and child count, 0 mismatches; pipeline ATR == independent SMA-TR(14), max diff 0; naive walk twin 0 disagreements over 6,030 rows; production TP2-final (multi_tp_walk partial 0) outcome+fill bar 0 disagreements; forced rebuild identical. Descriptive, gross, not evidence: long 1,234 TP / 1,748 SL / 33 timeout (mean +0.246R), short 841 / 2,154 / 20 (mean -0.155R); same-bar stop/2R ambiguity 33 of 3,825 2R-touching rows = 0.9%; 32 of 3,902 stop exits gapped; median exit bar 4 (16 h); 1,040 of 6,030 rows enter on a candle with <16 children (516 candles have 12 — likely the daily break, UNVERIFIED). CORRECTED: I told the user H4 same-bar ambiguity "would likely be much more common"; measured 0.9%, identical to M15's 0.9%, because the 1xATR stop scales with the bar so the stop and the 2R target are equally likely to share a candle. Editing the module changed ledger_code_sha256, so the earlier M15 ledger went STALE (status named the field) and is being rebuilt. CLAUDE.md §3.5 row notes HtfProjection.
Belief Update / ROI / Goal: Goal: time-to-2R and control populations at a swing timeframe. Belief: ATR-scaled geometry makes the ambiguity rate timeframe-invariant (0.9% at both), so H4 is no less observable than M15 under this geometry; the H4 sample is small (6,030 rows, effective n far lower) so its +0.246R long mean is not evidence. Knowledge ROI: medium. Action: any H4 claim needs the sample-size and holdout discipline, not this table alone.
Open Questions: verify the 12-child buckets are the daily break; H4 horizon 40 bars = ~6.7 days vs M15's 10 h (same spec, different clock span); holdout gate, MCP views and consumer migration still not built; not committed.
Next Step: commit when asked; then holdout gate + MCP views + first consumer (ambiguity census).
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-19T22:48:48+05:30
Topic: Repair Claude authority, task routing and conditional lookups
Decision/Output: Qualified code authority, synchronized active-task/scoped trigger reads and no-write exceptions, repaired four missing role links, and added seven regression guards. 76 tests passed. Archived 39 of 59 log entries with conservation verified. Published HTML repair status. Live tool-free Claude test blocked by expired OAuth; no runtime behavior claimed verified.
Belief Update / ROI / Goal: Goal: reliable minimal-context harness. Written-contract regressions are checked; actual Claude decision/read/write behavior remains an explicit boundary.
Open Questions: Reauthenticate Claude before rerunning decision scenarios; actual file-read/write traces remain unverified. Shared-worktree construction gate remains blocked by unrelated changes.
Next Step: Rerun the prepared evaluator after authentication, then validate real read/write task traces.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-19T22:52:10+05:30
Topic: Direct Codex validation of repaired Claude harness
Decision/Output: Reran scoped suite: 76 passed, zero failed; existing stale-findings warning only. Checked 145 local links and directly reviewed six task scenarios. Updated indexed HTML evidence. Claude CLI retry blocked by expired OAuth; live execution remains unverified.
Belief Update / ROI / Goal: Goal: independently validate repaired instructions. Written-contract checks pass; avoid extending that conclusion to unobserved Claude tool behavior.
Open Questions: Actual Claude decision/read/write tracing needs valid authentication.
Next Step: Rerun prepared Claude evaluation after authentication; preserve task-scoped loading and honest validation boundaries.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-19T23:55:07+05:30
Topic: Resolve named behavior rulings and reconcile failure ledger
Decision/Output: Repaired nullable gate-rejection logging while keeping CONTINUATION unsupported; corrected active E01 expectations, transport/identity bindings, strict S7 nonfinite behavior and ATR-relative fixtures. 317-case behavior cohort passed; final binding and governing results recorded in JSON. Verified 63 exact ledger rows, open 389->326. Published behavior_rulings_20261119.html and refreshed the original failure report/tracker. No active config/account restriction changed.
Belief Update / ROI / Goal: Goal: correct declared behavior and close evidenced failures, not hide mismatches. Metadata consumers must select current vector bindings; legacy oracle identities remain distinct.
Open Questions: Historical FM-021 certification needs a current-object rebind; remaining ledger and shared-tree completion are open.
Next Step: Review remaining failure groups; preserve named residuals and governing-check evidence.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-20 (IST)
Topic: W4 BacktestRunner study harness on 3-month historical windows; synthetic only in tests
Decision/Output: src/research/study/backtest.py (backtest_window via data_ingestion.corpus_window.derive_window into the run folder; run_backtest records active/config version + pin). load_source refuses synthetic outside pytest (owner ruling). 23 W4 registry-only rows set (ONE_OFF / overrides). Kernel bridge (Phase 0) dropped: derive_window already exists.
Belief Update / ROI / Goal: Goal: every W4 study on a governed 3-month window. Belief: no kernel change needed; real 3-month BacktestRunner run = 405.6 s, 5,865 rows (78 warmup), 740 KB. load_ontology deep-copies the ontology per call (124.6 s of a 178.6 s synthetic run). Knowledge ROI: high. Action: ontology cache fix needs owner approval (feature-layer freeze) before Wave 2.
Open Questions: approve the load_ontology copy fix?; Wave 2 (20 BacktestRunner scripts) not started.
Next Step: migrate Wave 2 scripts with backtest_window/run_backtest.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Five-timeframe stack: flow review fixes 5-7 (strict engine artifact read, no cost fallback, shared owner for ladder helpers)
Decision/Output: New src/research/study/engine_artifacts.py owns funnel_counts + read_engine_artifacts + find_events_file (exactly one *_events.jsonl, at most one *_trades.csv; else EngineArtifactError) instead of newest-by-mtime. stack_engine uses it; retired research.timeframe_ladder.run re-exports it (same objects). stack_walk cost provenance = cost.provenance() (hasattr fallback removed). tests/research/test_engine_artifacts.py (5 tests, 8.4 s). Scoped: stack_engine/stack_walk/timeframe_ladder/study_registry/engine_artifacts 48 passed; doc_citations + topic_docs pass. Graphify reviewed: not adopted (static call graph misses config/units defects; ungoverned INFERRED edges vs Semantic OS grounding; pyan .dot graphs exist).
Belief Update / ROI / Goal: Goal: trustworthy five-timeframe stack evidence. Belief: walk horizons (4..480) and the 96-bar embargo are bar counts, so D1/W1 cells are INSUFFICIENT by construction on 3-month windows, not only by size; BH is per timeframe, not across the stack. Knowledge ROI: medium-high. Action: fold horizon units + stack multiplicity into the Q2 contract seal; do not change evaluate constants unsealed.
Open Questions: Q2 (contract id, 3-month train/holdout, horizons per timeframe in time vs bars, multiplicity across 5 TFs); M15 parent H1 vs production H4; TF_KNOBS / D1-W1 windows / 26-week lead-in confirmation.
Next Step: owner answers Q2; then 2.4 P2 re-runs.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Five-timeframe stack: review issues 1-4 fixed (holdout gap per timeframe, pooled BH family, M15 on the active version, daily-bar test); tracker updated
Decision/Output: state_entry.evaluate: split_rows/evaluate take embargo_bars; new train_family; evaluate(survive=) uses an external pooled family (must match its own family, else ValueError); no keyword = sealed M15 contract unchanged (adds family_scope key). stack_walk: embargo_bars_for(tf) = 1 day in tf bars (M15 96, H1 24, H4 6, D1 1, W1 1); ONE BH family (q 0.10) pooled across W1 D1 H4 H1 M15, recorded in population_fingerprint.bh_family. stack_engine: TF_KNOBS["M15"] = {} (active parent H4, 16 per range; H1/4 override removed), PARENT_TF M15 -> H4. Tests: daily-spaced D1 test (1-bar embargo, h96/h480 dropped and counted), pooled-family test, evaluate default/refusal test, M15-active test; 75 scoped passed. Real XAUUSD 2026-02-01..04-30 re-run COMPLETED: M15 SWEEP 64 / RETEST 7 / 3 trades (was 59/4/1 under the H1 override); units W1 0 D1 1 H4 10 H1 39 M15 145; 5,176 rows; pooled family 0; 313 cells INSUFFICIENT. Tracker P11 row, history, next steps and index card updated; plan doc §2.2 note.
Belief Update / ROI / Goal: Goal: stack evidence that describes the trading config and is corrected for the whole stack. Belief: the earlier stack M15 was a different engine (H1 parent) - 1 trade vs 3 on the active config; 3-month windows give no cell with 30 train units on any timeframe, so the stack cannot produce a verdict at this size whatever the rules. Knowledge ROI: high. Action: the owner's train/holdout rule (or a longer evaluation population) is the real gate, not more walk code.
Open Questions: owner seal of MC-STATEENTRY-STACK-XAUUSD-V1 incl. the two DRAFT rules; TF_KNOBS / D1-W1 windows / 26-week lead-in; tracker page width not checked (pane hidden), index page not opened (too large for the pane).
Next Step: owner Q2 seal; then 2.4 P2 re-runs.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Owner confirmed the stack's proposed settings; train/holdout rule explained
Decision/Output: Owner "confirmed" (read as the open list from the previous turn): TF_KNOBS (M15 = active version), D1/W1 FEATURE_WINDOWS, W1_LEAD_IN_WEEKS 26, the 1-day holdout gap per timeframe, the pooled BH family. Comments in stack_engine / timeframe_stack / stack_walk and the tracker P11 row now say CONFIRMED 2026-11-23. Contract id stays a DRAFT; the 3-month train/holdout rule is not decided (options A within-window 70/30, B pooled rolling train windows + one later untouched holdout window, C lower N_MIN; recommended B).
Belief Update / ROI / Goal: Goal: a sealable stack contract. Belief: the remaining gate is population size, which only the train/holdout rule can solve. Knowledge ROI: medium. Action: owner picks A/B/C.
Open Questions: train/holdout rule choice; contract id name.
Next Step: implement the chosen rule, then seal; then 2.4.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Option B data: fresh MT5 XAUUSD M15 fetch to today; blocked at the human clock declaration
Decision/Output: fetch_and_verify_mt5.py --symbols XAUUSD --timeframes M15 --start 2023-11-20 --end 2026-11-24 --out data/mt5/XAUUSD_M15_fresh_20261123: range request empty, fallback copy_rates_from_pos wrote 47,088 bars 2024-11-22 19:45 .. 2026-11-20 23:45 (source clock). Broker M15 depth is about 2 years (less than the reviewed joined file 2024-05-22..2026-10-06, 56,215 rows). Overlap with the joined file: 44,036 timestamps, all byte-identical; 0 bars inside its range that the joined file lacks; 3,052 new bars after 2026-10-06. Strict verify stopped at the clock gate (no record) as designed; nothing quarantined, nothing overwritten.
Belief Update / ROI / Goal: Goal: one corpus 2024-05-22..2026-11-20 for option B. Belief: the fresh file is on the same broker clock (mt5_icmarkets_xau) by byte-identical overlap; history before 2024-05 is not available from this broker. Knowledge ROI: medium. Action: owner declares the fresh file's clock, then corpus_join (joined file + fresh) and declare_joined_clock.
Open Questions: owner clock declaration; option B window layout (train windows, holdout = latest 3 months).
Next Step: on the owner's yes: declare clock, join, verify, then build the B runner.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Option B built (joined corpus to 2026-11-20, pooled train/one-shot holdout); 4 of 7 train windows fail closed on a timeframe with no sweep
Decision/Output: Owner approved the fresh-file clock + option B layout. Clock declared (review_ohlcv_clocks, mt5_icmarkets_xau; detector independently LOOKS_MT5_SERVER_NY_DST high). corpus_join of the reviewed 2024-05-22..2026-10-06 file + fresh fetch -> data/mt5/XAUUSD_M15_2024-05-22_to_2026-11-20/XAUUSD_M15.csv (59,267 rows, sha ae67f5b9131a, overlap 44,036 identical), joined clock declared, full sequence-checked admission PASS. New: research.study.stack_run (stack body shared), research.study.stack_pooled (freeze_train / claim_holdout / evaluate_holdout; window rows only; no overlapping train windows; same corpus + active version; >= 1 full day gap; freeze never rewritten; one exclusive holdout claim on the reserved window; frozen train-rows hash re-checked), evaluate.evaluate_split + public cell_key, stack_walk writes entry_walk/engines.json, scripts/research/timeframe_stack_pooled.py (SCR-542; --source = holdout window; --phase train|holdout). 6 synthetic tests (9.99 s). Train windows: 2024-11-21..2025-02-20, 2025-02-21..05-20, 2025-05-21..08-20 FAIL (W1 39 candles, no sweep); 2025-08-21..11-20 FAIL (D1 67 candles, no sweep); 2025-11-21..2026-02-20, 2026-02-21..05-20, 2026-05-21..08-19 COMPLETED (M15 units 156/125/175, W1 0 each). Nothing frozen, holdout not claimed or run.
Belief Update / ROI / Goal: Goal: enough pooled train population. Belief: in the 2024-25 gold trend W1/D1 often make no sweep for months, so "no feature row = fail the whole run" removes 4 of 7 windows, and keeping only windows with sweeps would be a data-dependent selection. Knowledge ROI: high. Action: owner decides how a timeframe with no sweep is treated before freezing.
Open Questions: no-sweep timeframe rule (empty-but-recorded vs fail closed vs longer lead-in).
Next Step: owner ruling; then rerun failed windows if needed, freeze train, run holdout once.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Verified the "no sweep" stops on the stack's own D1/W1 bars
Decision/Output: Scratch recount (causal_structure_series parity function on build_htf_frame bars from each run's own inputs; swing k=2): failed windows 1-3 W1 sweeps 0/0 (D1 4/0, 1/0, 1/1); window 4 D1 0/0 (W1 1/0); completed windows 5-7 have sweeps on both (D1 2/1, 3/4, 1/1; W1 2/0, 1/1, 0/2). Matches every stack stop and pass. A first scratch count on plain calendar-day bars disagreed for D1 (2 sweeps): different day buckets; a second scratch count read a frame without the liquidity_sweep column (all zeros) - both discarded. No repo change.
Belief Update / ROI / Goal: Goal: trust the failure before changing the rule. Belief: the stops are a market fact of the 2024-25 gold uptrend (weekly/daily highs broken by closes, lows not revisited), not a bug. Knowledge ROI: medium. Action: owner chooses A/B/C for a no-sweep timeframe.
Open Questions: A/B/C.
Next Step: implement the choice; rerun windows 1-4; freeze; holdout once.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Option A no-sweep ruling implemented; 7 train windows run; option B training frozen with 0 survivors; holdout held unspent
Decision/Output: feature_pipeline.NoSweepInFrameError (ValueError subclass, same behavior for other callers) -> htf NO_SWEEP_STATUS; build_stack carries a D1/W1 with no sweep as PRESENT (status NO_SWEEP_IN_HISTORY, bars kept, 0 feature rows), any other missing feature row still fails; run_stack_engines(no_sweep=) writes bars, skips the engine, zero funnel (only D1/W1 allowed); walk/engines.json/fingerprint carry the status. Tests updated/added (67 + 80 scoped pass). Rerun of the 4 failed windows: all COMPLETED (W1 NO_SWEEP in windows 1-3, D1 in window 4). timeframe_stack_pooled --phase train on all 7 runs (corpus ae67f5b9131a): pooled rows W1 0 / D1 204 / H4 2,268 / H1 9,718 / M15 30,858; family 179 cells; 0 BH survivors (lowest p 0.009, M15 ENTER_EXPANSION long structural h4; first-rank threshold 0.1/179 = 0.00056); 43/179 cells positive, all long. Freeze at results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V1/train_freeze.json. Holdout 2026-08-21..2026-11-20 reserved, not claimed.
Belief Update / ROI / Goal: Goal: find a stack state-entry edge that survives correction. Belief: on 2024-11..2026-08 XAUUSD no engine entry cell on any timeframe is distinguishable from noise after one stack-wide correction; the positive cells are long-only, consistent with gold drift (F-086/087/088 pattern). Knowledge ROI: high (a clean train-side null over 21 months and 5 timeframes). Action: do not spend the holdout on a 0-survivor contract; a finding entry needs the E-001 pre-registration review before it is registered.
Open Questions: spend the holdout anyway?; register the train null as a finding?
Next Step: owner decision on the holdout; then 2.4 / P-items.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Owner ruling: option B holdout stays unspent
Decision/Output: Owner: "Keep it unspent". The holdout 2026-08-21..2026-11-20 of MC-STATEENTRY-STACK-XAUUSD-V1 is reserved in train_freeze.json, never claimed (no holdout_claim.json), nothing walked. Tracker next-steps line updated. No code change.
Belief Update / ROI / Goal: Goal: keep the one-shot check meaningful. Belief: with 0 train survivors the holdout cannot change a verdict; spending it would only burn the window. Knowledge ROI: medium. Action: any later stack contract version uses a newer window; the train null is not yet a registered finding (needs E-001 pre-registration review).
Open Questions: register the train-side null as a finding?
Next Step: 2.4 (P2 re-runs) or the finding registration, on the owner's call.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Account D goal and docs: G001 re-pointed, stale TP1 docs fixed, Stellar 2-Step rules read from FundedNext; max-loss floor in normal backtests NOT added (intentional separation)
Decision/Output: Verified the four pasted claims at source. (1) G001 stale CONFIRMED (BTC/ETH/BNB, 0.005, H1): active config goal -> instruments XAUUSD, risk_per_trade 0.015, structure H4, max_drawdown 0.10 kept (= firm 10%); trades_per_month/avg_rr/win_rate/expectancy left (owner's targets); enforce stays false; _comment_goal_account_d_2026_11_23 added. params untouched, config_hash load OK. (2) Stale TP1 docs: SEM-017 description superseded-in-production note, v3->v4 (no identity change); multi_tp_walk.py docstring note. F-088 was ALREADY corrected 2026-11-18 (table row + entry) - claim stale, no edit. (3) Max-loss floor in normal backtests: NOT done - firm_rules.py:23-26 keeps C8d.2 to one trial / live trial by design (in a many-trial research run it would freeze every later trade): INTENTIONAL SEMANTIC SEPARATION. (4) FundedNext KB: no time limit (8021073, 17255124); EAs allowed MT4/MT5 below $50K (8020763, 8021076); Quick Strike < 30% of profit from trades closed within 30 s (17255124, 14702484); no Stellar 2-Step consistency rule found (UNVERIFIED absence). Account D _source notes updated in the active config and configs/research/accounts/account_d_stellar_2step_6k.json. automated_orders_allowed left false (it gates live/mt5_bridge automated orders; flipping needs the owner). Tests: 142 passed; 3 failures in tests/features/test_ontology_config_parity.py reproduce without these edits (pre-existing).
Belief Update / ROI / Goal: Goal: account D pass. Belief: the firm side is now confirmed except the consistency rule; the blocker is edge (train null today), not rules. Knowledge ROI: medium. Action: owner decides automated orders and G001 performance targets.
Open Questions: allow automated orders on account D?; G001 performance targets (trades/month, win rate, expectancy) for D?
Next Step: owner answers; then 2.4 / finding registration.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Design discussion: M15 with multi-timeframe context + which FMs could enter the flow (no build)
Decision/Output: Read-only grounding. The linked stack design runs each timeframe independently; no M15<-HTF link exists. htf.HTF_FEATURE_COLUMNS carries only candle-shape/volatility (no structure/sweep). Outcome-free count over the 7 option-B train runs (scratch htf_alignment_counts.py, point-in-time: HTF event known at bar close, K=4 HTF bars): 1,140 unique in-window M15 units; same-direction HTF sweep H1 73, H4 74, D1 75, W1 0; any HTF 210 (18%). Prior unused-FM list (2026-11-01 BTC scan, pre schema 11-13, may be stale): swing_high/low, displacement_flag, candle_range, wicks, true_range, trend_strength_raw, session, change_of_character, rsi_state. No R read; nothing written to the repo.
Belief Update / ROI / Goal: Goal: a M15 entry rule that uses the higher timeframes. Belief: an aligned subset is ~210 units in 21 months, so a multi-TF test only has power as a small pre-registered family; an HTF "with the trend" filter will mostly pick longs in this uptrend, so the long-only and random-entry controls are essential. Knowledge ROI: medium. Action: owner picks the meaning (filter / label / HTF targets), the context set, and the holdout hand-over before any design is written.
Open Questions: meaning of multi-TF for M15; context set; FM set; family size; hand V1's unspent holdout to the new contract?
Next Step: owner answers; then write the pre-registration and build.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: FM walk-through, step 1: duplicate census of configs/formulas/market_ontology.yaml (read-only)
Decision/Output: 296 unique FM ids in 304 entries (8 repeats are distinct_from cross-references or the FM-030/031 migration_candidates listing). semantic_equality = "UNVERIFIED" on all 296. Source of the pasted "157 per-candle / 139 other" split not found in this checkout (UNVERIFIED). Scratch scans (identical formula, shared impl, name/alias collision, pairwise similarity >= 0.92): true duplicate candidates = FM-011~FM-103 (upper_wick_ratio), FM-012~FM-104 (lower_wick_ratio), FM-130..139 (atanh of the tanh slot, capped ~8.66 ATR, lossy) ~ FM-252..261 (direct signed ATR distance); FM-030/031 listed twice. Not duplicates: mirror pairs (upper/lower, bull/bear, h/l), FM-072/073 (same template, different inputs), FM-021/FM-095 (legacy vs E01 gate), shared-impl multi-output functions; FM-197..200 already retired. No repo change.
Belief Update / ROI / Goal: Goal: a clean FM list before choosing flow inputs. Belief: the registry has few exact duplicates (2 pairs + one 10-FM reconstructed family); most "similar" FMs are mirrored sides. Knowledge ROI: medium. Action: owner rules each group; prune = lifecycle retired + superseded_by, never delete.
Open Questions: rulings on groups 1-3.
Next Step: apply the owner's rulings, then step 2 (per-candle input classification).
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: FM duplicate prune applied (owner: "Retire", then "Fix for step 2 and step 3")
Decision/Output: configs/formulas/market_ontology.yaml: (1) FM-011/FM-012 (feature_compositions, research, no impl) -> lifecycle deprecated (the feature_compositions word; "retired" fails validate_registry), version 3, retirement_scope -> FM-103/FM-104 (which already declare equivalent_definition_of FM-011/012). (2) FM-130..139 (atanh of the tanh slot, capped ~8.66 ATR) -> deprecated, version 3, retirement_scope -> FM-252..261 direct signed ATR distance; impl binding kept for old artifacts. (3) migration_candidates FM-030/031: status proposed_correction -> migrated + registered_as derived_metrics.<name> (the registered parity_verified entries); block comment records it; tests/test_b0b1_feature_semantic_migration.py test renamed and now checks the migrated record and the registered entry. Evidence: validate_registry() == [], validate_semantic_registry() == []; all 25 ontology-reading test files (minus census_closure_85_5 and ontology_config_parity, both red before any edit): 13 failed / 279 passed both before steps 2-3 and after, same 13 ids, each also failing with all edits stashed. Definition pages (build_definition_pages.py) not regenerated.
Belief Update / ROI / Goal: Goal: one definition per quantity before choosing flow inputs. Belief: the registry had 2 duplicate pairs + one 10-FM reconstructed family + one stale proposal listing; all now point at a single live definition. Knowledge ROI: medium. Action: next walk-through step = which per-candle FMs can be flow inputs.
Open Questions: regenerate definition pages?
Next Step: FM walk-through step 2 (per-candle input classification).
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: FM walk-through step 2: per-candle input sort + scale-free forms FM-315..FM-333 (owner: "Aim for semantic equivalence", "Build")
Decision/Output: Sort (read-only): 142 live per-candle FMs = 112 scale-free + 10 price-unit with an existing scale-free twin + 20 price-unit with none; 154 not inputs (104 decision-chain, 32 broker/tick, 5 raw OHLCV, 12 deprecated, 1 report). Build: src/features/scale_free.py (size_over_atr = size / atr_absolute; level_distance_atr = signed (close - level) / atr_absolute via smc._geometry.raw_signed_atr_distance), registered in derived_registry; 19 derived_metrics entries FM-315..325 (lengths: FM-001..005, 040, 047, 048, 296, 297, 285) and FM-326..333 (levels: FM-043, 044, 147, 148, 066, 067, 140, 141), each with scale_free_form_of, conversion, implementation_conformance VERIFIED + conformance_evidence, semantic_equality EQUAL + semantic_equality_scope (equal up to the per-bar ATR scale; source conformance not re-verified). FM-287 spread points dropped: points / price-ATR is dimensionally wrong and points x point = FM-285, so it shares FM-325. Z-score rejected (different meaning). Freeze pin: accepted_future_programs += FM-SCALE-FREE-INPUTS-V1; source SHAs NOT refreshed (pin already drifted before this change). Definition pages regenerated (--check OK). Evidence: validate_registry() == [], validate_semantic_registry() == []; tests/features/test_scale_free_inputs.py 16 passed; 60 ontology-reading test files: 44 failed / 1127 passed, and 43 of those 44 also fail with the 3 edited files stashed; the 44th (test_definition_pages) fixed by the rebuild. Not wired into any flow or vector; no series-level (frame) helper yet.
Belief Update / ROI / Goal: Goal: per-candle flow inputs that mean what their source means. Belief: lengths and levels need different conversions; one blanket rule would change meaning for levels. Knowledge ROI: medium. Action: next walk-through step chooses which inputs a flow consumes.
Open Questions: frame-level helper for flow use; the E01 pairs and FM-128/129 exclusions.
Next Step: FM walk-through step 3.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-23 (IST)
Topic: Verify the sources of FM-315..FM-333 (owner: "Verify")
Decision/Output: tests/features/test_scale_free_source_conformance.py (13 tests, synthetic bars, active-config periods): an oracle written from each declared formula, never calling the code it checks. PASS for FM-001..005 (candle_math), FM-040 true_range, FM-074 atr_absolute (column atr_14_raw), FM-147/148 Bollinger (sample std, full window), FM-047/048 MACD (adjust=False EMA), FM-043/044 EMA (to float32 storage, rtol 1e-6), FM-066/067 last swing price (strict pivot, published k bars late), FM-140/141 nearest active level and FM-296/297 sweep overshoot (MKT-L01: SWEPT = strict pierce and close back; else BROKEN = close strictly beyond), plus a hand-built sweep/break case, and FM-285 spread_price. Findings: (1) DOC_DRIFT: FM-045/046/066/067 declare "centered rolling-max", but code since 2026-10-21 (user bug fix) needs a strict extreme (a tie is not a pivot); the declaration was not edited. (2) EMA columns are stored as float32 (about 1e-4 at price 2000), which the declaration does not state. (3) FM-296/297 exist only when sweep_semantics = e01_lifecycle (active config: yes). (4) The test_strategy_price_fm_registration failures are a pre-existing cp1252 read of the active config (the "—" byte was there before 2cbec17f), not a Bollinger value error. implementation_conformance was NOT flipped to VERIFIED: on vector-slot entries (FM-001, 002, 043, 044, 047, 048) that would change what semantic_equivalence lets a model load; that needs an owner decision.
Belief Update / ROI / Goal: Goal: scale-free inputs whose sources are proven. Belief: all 20 sources compute what they declare, except the undeclared strict-tie rule and float32 storage. Knowledge ROI: medium. Action: owner decides the status flip and the FM-045 text fix.
Open Questions: flip implementation_conformance; fix the FM-045/046/066/067 formula text; FM-287 vs FM-288 for a per-candle spread; frame-level helper; which "study book" step 3 uses.
Next Step: owner rulings, then step 3.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24 (IST)
Topic: FM walk-through step 2 rulings applied (owner: "Mark as verified", "spread with recommendation", "3 build as described", "E study envelope")
Decision/Output: (1) implementation_conformance VERIFIED + conformance_evidence tests/features/test_scale_free_source_conformance.py on the 20 sources (FM-001..005, 040, 043, 044, 047, 048, 066, 067, 074, 140, 141, 147, 148, 285, 296, 297); semantic_equality left UNVERIFIED. Effect: the 6 vector slots among them (FM-001/002/043/044/047/048) can now reach MATCH in features.semantic_equivalence; tests/test_feature_semantic_equivalence.py::test_wick_size_alias_does_not_conceal_total_wick asserted UNVERIFIED for a reviewed mapping onto candle_range only because FM-002 was unverified, so it now sets the conformance state itself and checks both sides (UNVERIFIED without, MATCH with). (2) FM-334 bar_spread_atr = FM-288 rates.spread * FM-289 point / atr_absolute (features.scale_free.points_over_atr): the per-bar spread. FM-325 stays for live use (FM-285 is a live quote with no history). The corpus has no spread column: src/inout/mt5_candle_fetcher.py writes timestamp/open/high/low/close/volume only and drops rates.spread; not changed. (3) features.scale_free.scale_free_frame(df, swing_window=, point=): the 20 columns from a FeaturePipeline frame, ontology-driven (scale_free_entries), no pipeline/vector/schema change; FM-140/141 computed from the frame's swing_high/swing_low via level_lifecycle.nearest_active_levels (book starts at the frame's first row); absent spread column -> NaN, spread column without a positive point -> ValueError; missing pipeline column -> KeyError. Evidence: tests/features/test_scale_free_frame.py 4 passed (bar-by-bar parity with compute_derived, >1500 cells), test_scale_free_inputs.py 19 passed, test_scale_free_source_conformance.py 13 passed, test_feature_semantic_equivalence.py 16 passed; validate_registry() == []; definition pages rebuilt (--check OK). Freeze pin note extended (SHAs still not refreshed).
Belief Update / ROI / Goal: Goal: per-candle flow inputs a study can read. Belief: the inputs are now column-ready on any pipeline frame; spread is the one input with no history. Knowledge ROI: medium. Action: step 3 picks inputs through the study envelope.
Open Questions: how to bring rates.spread into history (corpus column vs sidecar file); step-3 study design (outcome, candidate set, test, correction); FM-045/046/066/067 strict-tie text fix still unapproved.
Next Step: owner confirms the step-3 study design.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24 (IST)
Topic: Bar spread as a corpus column (owner: "add the spread as a new column in the corpus file")
Decision/Output: src/inout/mt5_candle_fetcher.py writes a 7th column `spread` (rates.spread, terminal points, FM-288) on both fetch paths; earlier files keep 6 columns. New corpus version data/mt5/XAUUSD_M15_spread_20261124/XAUUSD_M15.csv (sha256 9b0d12cb8f8b..., 59267 rows, 2024-05-22 01:00 .. 2026-11-20 23:45 source clock) fetched with scripts/data/fetch_and_verify_mt5.py. Every row and every open/high/low/close/volume value is identical to the reviewed corpus data/mt5/XAUUSD_M15_2024-05-22_to_2026-11-20/XAUUSD_M15.csv (ae67f5b9131a), so its clock record (mt5_icmarkets_xau) was declared through review_ohlcv_clocks.py citing that match and this instruction. Strict fetch gate APPROVE (0 missing candles); corpus_store.load admits it; derive_window keeps the spread column; CandleLoader drops it (Candle has no spread), so studies join it by timestamp. Point (FM-289) for XAUUSD = 0.01 (symbol_info). 4861 bars (8.2%) carry spread 0, concentrated 15:00-17:00 UTC: read as a real zero raw spread, kept as zero. Tests: tests/data_ingestion/test_mt5_fetcher_spread_column.py 2 passed; clock/session/strict-gate tests 48 passed.
Belief Update / ROI / Goal: Goal: a per-candle spread input in history. Belief: the broker serves the spread for the full 2.5-year span. Knowledge ROI: medium. Action: FM-334 is measurable on M15 in studies.
Open Questions: HTF bars are in-memory projections of M15, so FM-334 has no native value on H1..W1 (unavailable there unless the owner names a projection rule).
Next Step: step-3 study over the 142 per-candle inputs.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24 (IST)
Topic: FM walk-through step 3: input selection over the per-candle inputs (owner: "E study envelope", "142 per-candle inputs") -> F-136
Decision/Output: src/research/study/input_selection.py + scripts/research/fm_input_selection.py (study envelope, two phases). Candidates = the step-2 rule on the registry: 132 (the 142 minus 30 price-unit inputs, plus their 20 scale-free forms FM-315..334); 116 measured as pipeline columns, 16 engine-side/live-only not measured. Inputs phase per option-B train window (7 runs, each named in results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V1/train_freeze.json): recorded bars per timeframe -> FeaturePipeline (timeframe_stack.feature_cfg) -> scale_free_frame, M15 spread joined from the spread corpus, values at each PRIMARY-arm entry bar. Select phase: per tf x contract cell, thirds by the cell's own cuts (by value when <= 3 values), part vs rest Welch two-sided, n >= 30 both sides, one BH family q 0.10. Run results/studies/fm_input_selection/20261123T225734Z-b8c167: family 21,102, 0 survivors, min p 3.6e-5, p-value shares at chance (1.16% < 0.01, 5.36% < 0.05); testable cells M15 84, H1 26 (D1/H4 parts under n 30, W1 0 rows). Holdout 2026-08-21..2026-11-20 not read (select's --source must equal the reserved window and is never loaded). Registered: study_registry.json + script_registry_stubs.jsonl (one row each, no renumbering); finding F-136 + export. Tests: tests/research/test_input_selection.py 10 passed (planted input survives, noise does not); findings/study-registry tests 37 passed.
Belief Update / ROI / Goal: Goal: choose the inputs the flow uses. Belief: inside the CRT engine's entries no single candle descriptor separates good trades from bad on train; step 3 yields no input to filter on. Knowledge ROI: high (closes a large search cheaply). Action: stop searching single-input filters on these entries; any next step is a different entry set or a combined model, which is an owner decision.
Open Questions: what the flow should do given no input separates outcomes; the 16 unmeasured inputs (engine-side state) need the engine's own event stream to test.
Next Step: owner decides the next walk-through step.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24
Topic: FM walk-through step 3b design: inputs on a different entry set + input combinations (proposal only)
Decision/Output: Proposed (no code yet): E1 every-bar control entries (fixed_atr geometry, close-only walk, non-overlapping spacing) for the 116 inputs; combinations via leave-one-window-out cross-validated models (ridge on ranked inputs + sklearn gradient boosting) on the 7 train windows, scored out-of-fold, one BH family. Holdout stays unspent.
Belief Update / ROI / Goal: Goal: find any per-candle input signal for the flow. Belief: F-136 null holds for single inputs on CRT entries only. Knowledge ROI: medium. Action: wait for owner design confirmation.
Open Questions: entry set choice; spacing rule; model choice.
Next Step: build after owner confirms.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24
Topic: FM walk-through step 3b built and run: every-bar control entries + cross-validated input combinations (F-137)
Decision/Output: Code 7cb6b871 (every_bar_rows, combine ridge_rank+gbm leave-one-window-out, --entry-set, y_gross/cost_r + diff_gross/diff_cost_r). Clean re-run reproduces F-136 (21,102 / 0). combine crt 192 / 0. every_bar select 7,220 / 15 survivors (4 inputs); every_bar combine 56 / 12. No surviving part is net positive except H1 FM-116 T2 long h40 (+0.40R, n 79, non-monotone, mirrored by short). M15 survivors: longs = cost arithmetic (diff_gross ~0), shorts = calm-period drift in rising train market. H1/H4 model survivors rank backwards. M15 every-bar model scores track -cost (rho 0.61/0.46) not gross R (0.04/0.03). Registry row pinned W4. Test classes timed: TestCombine ~6.6 s (< 10 s, not slow).
Belief Update / ROI / Goal: Goal: find a per-candle input the flow can filter on. Belief: inputs carry volatility/cost information, not entry edge, alone or combined, on CRT or every-bar entries. Knowledge ROI: high (closes the input-filter branch on train). Action: stop searching input filters on these entries; next walk-through step is the owner's call.
Open Questions: next walk-through step; whether to use cost/vol inputs for sizing or trade skipping (cost control, not edge); HTF cells too small to test.
Next Step: owner decides the next step; holdout stays unspent.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24
Topic: F-137 limits traced through multi_tp_walk (HTF cells small, W1 empty, fixed model settings)
Decision/Output: HTF small = bars stop at window end + horizons are bar counts (4..480) in each tf's own bars; walk_unit returns None without `horizon` forward bars, so D1 h96/192/480 always dropped (88/88), h40 76/88; H4 h480 all, h192 280/374; CRT HTF entries rare (D1 22, H4 117 over 7 windows). W1 = 26-week lead-in + ~13 in-window weeks; 3/7 windows no weekly sweep (engine NO_EVENTS, features NO_SWEEP_IN_HISTORY), other 4 have 0 in-window entries. GBM settings: small/large variants, 18/18 combos top third net negative; H1/H4 rho flips sign. Recorded as dated addendum on F-137.
Belief Update / ROI / Goal: Goal: know whether the limits hide a signal. Belief: HTF/W1 untestable by contract design (window-bounded walk, bar-count horizons), not by data error; model settings not the reason for the null. Knowledge ROI: medium. Action: owner decides whether to walk into next window's bars (never past 2026-08-20) or use wall-clock horizons.
Open Questions: contract change for HTF horizons.
Next Step: owner ruling on HTF horizon rule.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24
Topic: HTF horizon options compared by walkable-trade counts (owner quoted both options; counts only, no outcomes read)
Decision/Output: Scratch count over the 7 train windows (entries with enough forward bars). Wall-clock = M15 duration ceil to tf bars (same rule as stack_walk.embargo_bars_for). CRT entries: D1 max 22 under every option (now h40 3, h96+ 0; next-window h96 17, h480 0; wall-clock 22/22/19); H4 117 max (now h480 0; next-window 89; wall-clock 106); W1 0 under every option. Every-bar D1: now 0 at h96+; wall-clock 700 at h4..h96. Wall-clock collapses horizons on HTF (D1 h4..h96 all 1 bar, W1 all 7 horizons 1 bar) so duplicate cells need merging. Walk-next lets a trade's outcome overlap the next window's bars, which crosses the leave-one-window-out fold boundary.
Belief Update / ROI / Goal: Goal: make D1/H4/W1 testable. Belief: either option recovers long horizons on H4 and D1 every-bar; neither raises D1 CRT above 22 entries or gives W1 CRT any entry: entry rarity, not the walk, is the binding limit there. Knowledge ROI: medium. Action: owner picks one option; no contract edit yet.
Open Questions: which option; merging duplicate wall-clock horizons.
Next Step: owner ruling.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24
Topic: Stack contract V2 (owner: "Both") built and re-run -> F-138
Decision/Output: Code 6861ff4d + feb22763: stack_walk.horizons_for (wall-clock, ceil, merged), extend_with (forward bars; first bar of either series may be partial; gap refused), stack_pooled.forward_candles/train_cutoff (train M15 joined, resample-projected, cut 2026-08-20), walk_end_ts on rows, input_selection._purge in leave-one-window-out; CONTRACT_ID -> V2, V1 freeze untouched. First V2 run failed on a real mismatch (W1 forward series' first week partial because the W1 lead-in starts earlier) and was fixed, not bypassed. V2 freeze: rows W1 0, D1 264, H4 2332, H1 10602, M15 31362; family 195, 0 survivors. select crt 21,824/0 (testable cells still M15 84, H1 28); select every_bar 9,636/11 (all net-negative M15 shorts); combine crt 196/1; combine every_bar 76/10. Leads (post-hoc per-window check): M15 CRT long-sweep ridge top +0.24R vs -0.41R h8 n79, 6/7 windows; H4 every-bar long gbm top +0.14R vs -0.08R h3 n293, 6/7 windows. Tests 42 pass (stack_walk/pooled/input_selection); findings tests 17 pass after regenerating data/findings.jsonl (stale since F-137). Plan doc w4-open-items gets a V2 paragraph (DOC_DRIFT: "horizons stay bar counts").
Belief Update / ROI / Goal: Goal: test the HTF stack honestly. Belief: HTF thinness was mostly CRT entry scarcity, not the walk; with fitting horizons D1/H4 every-bar cells show nothing; two train rankings are the first leads, not results. Knowledge ROI: medium. Action: stop hoping the walk rule unlocks HTF CRT; either lead needs a pre-registered holdout test.
Open Questions: whether to pre-register one lead for the holdout (one shot for V2); W1 CRT has 0 entries under any rule.
Next Step: owner decides.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24
Topic: Design draft: timeframe stack (context/setup/trigger FM roles) + payout goal, two trigger tracks
Decision/Output: docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md (PLANNED, not approved). Owner rulings: goal = payout, no fixed trade count; min payout = firm minimum withdrawal, crypto/card $20 (FundedNext help article 12673935, read in browser 2026-11-24; KB tool returned Server Error x4); both tracks in parallel (A CRT trigger + HTF filter, B any trigger FM), recorded together, separate test families. Measured: market_ontology.yaml 316 FM ids, 212 with taxonomy.category, none with a strategy role or timeframe; account D has phases/limits/80% share, payout cycle 21/14 only in the research account file, no min-withdrawal or fee key; G001 goal.trades_per_month min 20 conflicts with the payout direction (not changed: active config). Reuse core.firm_rules.replay_trials / payout_split_usd; phase 2 + funded cycle to be added there.
Belief Update / ROI / Goal: Goal: a strategy that reaches FundedNext payouts. Belief: scoring by simulated payout turns the trade-count blocker into a measured cost instead of a gate. Knowledge ROI: medium. Action: wait for owner approval of the 4 decisions in the doc before any code.
Open Questions: FM role assignment owner; G001 trades_per_month ruling; config keys for $20 minimum and 3.5% fee.
Next Step: owner reviews the design doc.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-24
Topic: Implement the approved stack/payout design: payout path in core.firm_rules, account D payout keys, FM role draft, search size
Decision/Output: Owner "Approved Implement" (all 4 decisions). Built: core.firm_rules PayoutRules / payout_path (C0.6: phase 1 $480 -> phase 2 $300 -> funded cycles 21 then 14 days, share 0.8, $20 minimum else carry forward, 3.5% fee, balance back to initial after a paid cycle [assumed]) and payout_goal (C10.6: min payout check, max single / total paid, days to first payout; one path per firm day; no trade-count gate); replay_trials now shares _trial/_breach (31 existing firm tests pass unchanged). account_d_stellar_2step_6k.json phases.funded += min_withdrawal_usd 20, payout_fee_fraction 0.035 (strict). configs/research/fm_strategy_roles.yaml DRAFT (316 FMs: 59 context, 30 setup, 41 trigger, 12 exit, 177 none) + src/research/study/fm_roles.py (registry coverage check, stack order check, require_approved refuses runs while DRAFT, search_size). Stacks written: D1->H1, D1->M15, H4->M15, H1->M15, W1 as alternative context. Search size: track A 116,640, track B 4,782,240 candidates. Tests: test_firm_payout_path 9 (0.32 s), test_fm_roles 4 (4.39 s), test_firm_rules 21 (5.28 s); timings recorded. target_state_equation.md C0.6 + C10.6 added, target page rebuilt. Active config, ACTIVE_VERSION and G001 unchanged. Deviation recorded: roles in a separate draft file, not yet in market_ontology.yaml (user_approved authority).
Belief Update / ROI / Goal: Goal: a strategy that reaches FundedNext payouts. Belief: the full grid makes track B's test family too big for any candidate to survive correction; the search shape is now the binding design choice. Knowledge ROI: medium. Action: owner approves the role list and rules full grid vs staged search before the runner is built.
Open Questions: role list approval (and whether roles move into the ontology); full grid vs staged search; balance-reset-after-payout assumption; fee taken at the 3.5% maximum.
Next Step: owner reviews configs/research/fm_strategy_roles.yaml and the search-shape ruling in design doc §6.3; then build the search runner on train windows only.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-25
Topic: Role list approved; full-grid stack strategy search built and run on the train freeze (F-139, null); staged search written up for review
Decision/Output: Owner "Approved / And full grid and reviewing staged in detail". fm_strategy_roles.yaml -> APPROVED. Built src/research/study/stack_search.py (frames per train window: role-FM features per timeframe with avail = bar open + length, every-bar long/short walks at a one-day horizon, CRT rows; search: pooled-train state cuts, point-in-time joins to closed HTF bars, matrix grid per stack, one BH family per track, payout_goal on top candidates one trade at a time) + scripts/research/stack_search.py (study envelope, W4 override in study_registry), benjamini_hochberg_array (tested equal to the dict version), input_selection.tf_feature_frame extracted (window_inputs unchanged in behaviour, 18 tests pass), firm day cached in core.firm_rules (payout 13.8 s -> 3.9 s per candidate). Runs: frames 20261124T183430Z-b34bf0..20261124T183936Z-2f3003, search 20261124T185316Z-2ac7c1. Results: track A 20,704 tested, 65 survivors all negative; track B 2,145,840 tested, 1,534,756 survivors that are cost-losing subsets + overlap; best positives = W1-uptrend longs from 2 rally windows; one trade at a time best p 3.0e-6 vs threshold 4.7e-8. Payout: 79 of 356 simulated candidates reach a $20 payout, max $747.27, on the same drift. F-139 registered (Likely, VALIDATED). Design doc §7 staged search detail (window split recommended), §8 grid results + 5 fixes for a meaningful rerun. TestCombine marked slow (14.4 s).
Belief Update / ROI / Goal: Goal: a strategy that reaches FundedNext payouts. Belief: every-combination HTF context + setup + trigger on train finds nothing that beats cost; the best-looking rules are gold-rally drift; a test vs 0 on overlapping every-bar entries cannot select strategies. Knowledge ROI: high (closes the grid route as designed). Action: stop the vs-0 grid; any rerun uses excess-over-baseline, one-trade-at-a-time, per-window rules fixed in advance, or the staged split search.
Open Questions: owner choice between staged search (§7) and a corrected grid (§8.5); de-duplicate role FM forms; holdout still unspent.
Next Step: owner reviews design doc §7 and §8.5 and picks the next search shape.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-25
Topic: Corrected full grid (owner "corrected grid") + rotation null control -> F-140, no strategy
Decision/Output: stack_search search phase rewritten to the design §8.5 rules (no switch; F-139 test replaced): excess net R over the same-window/timeframe/direction baseline (track B every-bar, track A all-CRT), day-clustered tests, duplicate FM forms dropped by identical state codes, window rule (>=5 entries in >=3 windows, excess>0 in >=2/3), one-trade-at-a-time confirmation (plain p <= survivors x q / tests). Synthetic tests 7 (planted edge passes, window drift alone does not, duplicate rows in a day count once; 6.0 s). Run 20261124T192320Z-4224ae: track A 12,072 tested, 3 survivors, 0 confirmed; track B 1,236,194 tested, 2,702 survivors, 118 confirmed (111 net-positive one at a time, median +0.24R, 57 distinct trade sets). Null control (scratch null_control.py: outcomes rotated 5-25 whole days per window): seed 1 72 confirmed / 4,549 survivors, seed 2 97 / 5,100; real 118 / 2,702; p<=0.05 mass the same. F-140 registered; design doc §9.
Belief Update / ROI / Goal: Goal: a strategy that reaches FundedNext payouts. Belief: with honest baselines the grid finds nothing a rotation null does not also find; persistent HTF states x multi-day gold trends defeat day clusters. Knowledge ROI: high (the null is the right yardstick for any further search). Action: no more grids judged by analytic p-values; thresholds must come from a null, week clusters, or separate selection/test windows.
Open Questions: owner choice of next step (null-calibrated threshold, staged with window split, or stop the FM-combination route); only two null seeds.
Next Step: owner decides.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-25
Topic: Staged stack search with window split + null-calibrated pass bars (owner chose both) -> F-141, stage 1 passes nothing
Decision/Output: new src/research/study/stack_staged.py + scripts/research/stack_staged.py (SPEC W4, registry W4), reusing stack_search universe/options/cluster test/one-at-a-time/payout. Rules fixed before the run (design §10.1): context on windows 1-3, setup 4-5, trigger 6-7; pass bar per stage+track = 10% quantile of the null's smallest positive-mean p over the stage family under 200 outcome rotations (seed 20261125); keep <=25 per pair/track/direction; final = stage 3 + one-at-a-time excess > 0. Tests 4 synthetic (planted edge passes every stage, no edge no final pass, roll stays in window, one window per stage; 6.7 s). Run 20261125T043121Z-e72437: stage 1 track B 1,058 tests, threshold 4.2e-11, real best p 0.0024; track A 748 tests, threshold 5.9e-5, real best 0.0060; nothing passes, stages 2-3 empty. Post-run flaw: no day floor, few-day contexts (4-7 days) set the null's tiny p; descriptive day-floor check (>=10/20/30 days) leaves real best p at/above the null median every time. Rotation step is 96 bars/"day" vs ~75 actual (wording fixed in docstring). F-141 registered; design §10.2.
Belief Update / ROI / Goal: Goal: a strategy that reaches FundedNext payouts. Belief: no HTF context state of the approved role list beats its own rotation null on unseen windows; with F-139/F-140 the FM-combination route over this role list is exhausted. Knowledge ROI: high (closes the route with a valid test). Action: stop FM-combination search; next search needs a different hypothesis or input.
Open Questions: what replaces the FM-combination route (owner); holdout still unspent; F-138 leads untested on holdout.
Next Step: owner decides the next hypothesis.
---
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Trace one long trade step by step in the latest engine run with trades
Decision/Output: Latest engine backtest (run_20261120_122143, active version) had 0 trades. Used the latest study engine run instead: run_20261126_124606 (timeframe_stack 20261126T124428Z-40d2aa, M15, window 2026-05-20..08-19, 4 trades). Traced CRT-0002 LONG: sweep 06-08 22:15 @4322.81 -> displacement 06-09 01:15 (body 0.735, close 4335.50) -> expansion 02:30 -> retest 07:45 (depth 3.31 <= 3.39) -> approved 08:00 score 0.3955 vs 0.30, LONDON -> entry 4331.69 (fill 4331.865), SL 4321.01 (sweep wick - 0.2 ATR), TP1 4347.71 (1.5R), TP2 4353.04 (2R) -> worst -0.71R at 09:15 -> TP1 and TP2 both touched in the 13:45 bar (high 4363.75) -> +2.0R gross, +1.94R net. Read-only.
Belief Update / ROI / Goal: Goal: show how the engine executes a trade. Belief: unchanged; one winner is an example, not evidence. Observed: the run's input CSV is stamped 3h ahead of engine UTC (broker clock), matching the known clean_labels clock issue; trade row shows reconciliation_status MISMATCH (-4,422.83 INR), not investigated. Knowledge ROI: low. Action: none.
Open Questions: Why reconciliation MISMATCH on CRT-0002 (tax 3,611 INR?) - not investigated.
Next Step: owner choice: Holdout-test EXECUTION or Check price zones.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Owner "Fix" of two items from the CRT-0002 trace (window CSV clock; reconciliation MISMATCH)
Decision/Output: (1) Window CSV 3h ahead = INTENTIONAL SEMANTIC SEPARATION, no change: corpus_window.derive_window writes the parent's SOURCE timestamps (clock contract §13) and the .parent.json sidecar carries the clock; the engine converts on load. My earlier direct pandas read bypassed corpus_store.load. (2) CONFIRMED DEFECT (execution_state_equation.md §13 CR-05 contract "TP2 same-session books exactly its admission estimate"): reconciliation re-taxed booked side at ledger rate 0.312 while firm_balance admission is priced at account rate 0.0 (C8a.5) -> every same-session TP2 MISMATCH by its tax. CH-reconciliation-admission-tax-20261129: evaluate_net_target detail gains tax_rate; TradeRecord.admission_tax_rate; check taxes booked pre-tax at that rate. Equal rates = old result. tests/test_cost_reconciliation.py 20 passed (9.3s, +1 new). Required checks 102 pass / 3 fail, none from this change (scale_free.py census WIP x2; F-142..144 untracked evidence). Real re-run of timeframe_stack 20261126T124428Z-40d2aa M15: same 4 trades, all economic fields identical; CRT-0002 -4422.83 and CRT-0003 -4021.95 MISMATCH -> MATCH 0.00. execution_state_equation.md CR-05 + fields row + real-trade note corrected; cite_pins --repoint moved 47 cites (8 mine in backtest_v2, 39 pre-existing crt_engine_v2 drift); both Equation Monitor pages rebuilt locally (drift 0), not republished. Completion manifest BLOCKED (shared uncommitted tree). Not committed.
Belief Update / ROI / Goal: Goal: trustworthy ledger checks. Belief: the MISMATCH labels on firm_balance runs were a checker defect, not a cost error; booked money and admission agree. Knowledge ROI: medium (removes a false alarm on every winning trade). Action: none further; stored runs keep old labels.
Open Questions: Republish the Equation Monitor pages (4igPTXjUp38LNXNH5VXWZJ, QM6zqUQPTy2WckTYh6NKij)?
Next Step: owner choice: Holdout-test EXECUTION or Check price zones.
---
