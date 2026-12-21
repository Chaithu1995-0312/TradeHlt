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
📝 SESSION LOG ENTRY
Date: 2026-12-01T12:23:27+05:30
Topic: V4-bound economic driver readiness
Decision/Output: Sealed LC-S3-ECONOMIC-DRIVER-V1 supplies canonical SE-1/B1 recosting and full frozen-family orchestration. Exported 54 synthetic tests and metadata preflight pass: 189 source caches, 29,873 exit joins, 28,526 eligible B1 bindings. Missing D6 and inactive-template probes reject before loaders; no actual outcomes or economic scoring. V4/V3 preserved.
Belief Update / ROI / Goal: Technical integration readiness is distinct from economic authorization. Rebuild both candidate and B1 net R from canonical gross R and joined physical clocks; never reuse label-clock net caches.
Open Questions: Only later explicit owner D6 authorization remains for an actual run; runtime and economic results remain unmeasured. Stage 3 NOT_STARTED; production authority absent. Global shared-tree completion remains separately blocked by unrelated changes.
Next Step: Supply a later D6 owner record bound to driver seal 27bfc448a742c34e9fd69f8270cc5eebe3e0c5fbcb99adceea29259a7eb8370d, reviewed V4, scope and checkpoint before any economic run.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T11:14:31+05:30
Topic: Immutable V4 cutoff and exit-clock repairs
Decision/Output: Both V3 P1 findings repaired in sealed V4. Historical cutoff is mandatory, pinned independently of decision bounds and retained in the prepared plan. All 29,873 exits join exactly to admissions, canonical clocks and V3 producer references. Draft and exported suites each passed 274 tests; four coherent-shadow negative cases reject stale labels, duplicates, wrong bars and altered producer references.
Belief Update / ROI / Goal: Preserve fixed source history separately from simulated inherited settlements; use producer anchors plus semantic joins rather than trusting checksums or aggregate counts alone.
Open Questions: Review V4 and verify the future canonical re-costing/clock/cache driver before separate D6 economic authorization. No economic scoring; stage 3 NOT STARTED. V3, prior seals and frozen 135/85/50 accounting preserved.
Next Step: Review sealed V4 before any authorized economic run; retain the closed economic entry and prohibit stale label-clock net R/cache inputs.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T10:48:08+05:30
Topic: Sealed V3 non-economic review
Decision/Output: Economic clearance BLOCKED by two reproduced P1 guards: bootstrap accepts a synthetic close 15 minutes beyond the original cutoff; metadata validator accepts a stale V2 entry label in a disposable exit receipt. All 244 existing tests pass on that shadow copy. Original package and all 29,873 actual exit associations remain intact and correct.
Belief Update / ROI / Goal: Separate decision-domain bounds from source observation cutoff. Byte seals and aggregate counts cannot replace exact admission/exit/clock joins.
Open Questions: New-version repairs and regressions, verified V3 re-costing driver and separate D6 authority remain required. No economic scoring; stage 3 NOT STARTED.
Next Step: Preserve V3; repair cutoff enforcement and exit-identity/clock binding in a new immutable version before any economic run.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T02:12:34+05:30
Topic: Canonical integration receipts and V3 clock resolution
Decision/Output: Owner-authorized counts-only reconstruction preserves frozen135/85/50 accounting. Actual metadata adapter passed85eligible populations/28,526IDs;41,105clock rows,189event sources,28HTF publication frames and29,873admission/exit timestamps bound. Independent reconstruction repeats admissions byte-for-byte. Sealed exported V3 suite244passed; no economic scoring.
Belief Update / ROI / Goal: Keep label cohorts separate from physical close decisions. Include reset/expiry and verified absence in context history. Retain43nontrading boundary records as fixed bootstrap segments. V3 requires canonical re-costing for candidate/B1 on clarified clocks;237grid records change night basis, so old label-clock netR/cache reuse is forbidden.
Open Questions: Separate D6 authority and a V3-compliant economic driver remain required. No actual return/PnL values exported; stage3 NOT STARTED. Prior seals and measured source unchanged.
Next Step: Review sealed V3 metadata/binding package before any authorized economic run; do not score with stale V2 label-clock inputs.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T01:28:10+05:30
Topic: V2 review and authorized non-economic preflight
Decision/Output: Scoped V2 review confirms both original P1 fixes; no new P1 confirmed. Static preflight matched all 86 job pins, dependencies, reviewed clock and seven sidecars. New metadata adapter plus unchanged V2 tests passed 197 cases. V1/V2 and frozen 135/85/50 accounting preserved.
Belief Update / ROI / Goal: Source-clock identity does not prove event close/publication time or admitted-population membership. Actual producer receipt remains required; no silent label-to-close shift is permitted.
Open Questions: Actual candidate/clock/publication/B-1 producer attestation and separate D6 authorization remain missing. Economic readiness BLOCKED; stage 3 NOT STARTED.
Next Step: Produce metadata-only canonical integration receipts, resolve any clock/window conflict before outcomes, and pass the new adapter before any authorized economic run.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T01:10:07+05:30
Topic: Lifecycle scoring method V2 P1 repairs
Decision/Output: V2 sealed; both P1 findings closed by synthetic regressions. Exact V1 boundary counterexample now has zero duplicate times and zero out-of-window entries. Fresh-attempt revalidation preserves package and V1 evidence. Two attempts each passed 155 tests with identical 10,000-path toy hashes. Frozen 135/85/50 accounting unchanged.
Belief Update / ROI / Goal: Boundary-safe inference is conditional on original partial firm-day segments; no observation deletion or rerolls. Revalidation evidence belongs outside immutable seals.
Open Questions: Separate D6 authorization and market-driver population/clock/publication/B-1 integration remain pending. Stage 3 NOT STARTED.
Next Step: Review V2 and complete authorized preflight before any economic run.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T00:44:01+05:30
Topic: Sealed scoring-package review
Decision/Output: CONFIRMED DEFECT; V1 is blocked for an economic run. Synthetic shared-boundary clocks produced five duplicate entry times and six out-of-window entries; payout rejected the sample. A disposable revalidation passed 141 tests but changed its sealed XML hash. ZIP scope-page navigation is incomplete. Original V1 bytes/source hashes remain intact; no repairs performed.
Belief Update / ROI / Goal: Component tests do not establish boundary integration or safe revalidation. Repair and reseal V2 before outcomes.
Open Questions: V2 repairs, market-driver integration and separate D6 authorization remain required.
Next Step: Address the two P1 findings in a new method version; stage 3 remains unstarted.
---
📝 SESSION LOG ENTRY
Date: 2026-12-01T00:21:55+05:30
Topic: Scoring-method validation and seal
Decision/Output: LC-S3-METHOD-V1 sealed against the unchanged 135-cell scope. 141 synthetic tests passed under a market/outcome read barrier; varying 10000-path bootstrap repeats matched exactly. Explicit canonical Account D buffer0 excludes the older mirror buffer90. DSR constants/degenerate guards, clustered inference, B-1, sizing, fees and chronology are pinned.
Belief Update / ROI / Goal: Pre-outcome component conformance is established; it is not market performance evidence or economic execution authority.
Open Questions: Separate D6 authorization and future market-driver input/integration attestation remain required.
Next Step: Review the sealed package before any authorized economic run. Stage 3 remains unstarted.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30T23:44:43+05:30
Topic: Stage-3 scope and search accounting freeze
Decision/Output: Frozen LC-S3-SCOPE-20261130-V1: accepted pooled-direction family of 135 cells; 85 eligible unscored and 50 frequency failures retained. SHA-256 sealed scope and ledger. BH family and declared search trial count stay 135; failed slots/neighbors retained. No additional directional family, grid refinement or extra rotation test.
Belief Update / ROI / Goal: Freeze chronology and full accounting prevent changing the search after outcomes. Frequency is not profit evidence.
Open Questions: Separate D6 scoring authorization and scoring-method/implementation preflight remain required.
Next Step: Validate and seal the scoring method before any authorized economic run. Stage 3 remains unstarted.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30T22:48:34+05:30
Topic: Frequency review before stage 3
Decision/Output: Sealed evidence unchanged. Counts admit 85 pooled cells; 64 have at least 100 long trades. Largest-window subtraction retains the floor for all 81 early-stage cells; four eligible retest cells have only 100–104 trades. Historical-rate planning supports 72 pooled cells for 100 new trades within 12 months.
Belief Update / ROI / Goal: Frequency supports further early-stage research, not profitability. The upward-move goal requires an explicit direction scope before outcomes.
Open Questions: Long-only versus pooled scoring; separate D6 authorization.
Next Step: Freeze scope and search accounting before any economic scoring; stage 3 remains unstarted.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30T22:15:29+05:30
Topic: S0-C checkpoint, baseline and counts completed
Decision/Output: Isolated commit d1af23f8; native hooks 991 passed, 4 skipped. Baseline 7/7 matches across 14 independent replays. All 189 corrected grid replays verified; 85/135 cells meet n ≥ 100. Report: outputs/s0c_lifecycle_counts.html. Original edits/index and published v3 preserved.
Belief Update / ROI / Goal: Frequency supports 27 sweep, 27 displacement, 27 expansion and 4 retest cells; zero approval cells qualify. Profitability remains untested.
Open Questions: Separate D6 authority for economic scoring.
Next Step: Review the verified frequency report before deciding on stage 3.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30T11:42:15+05:30
Topic: SE-1, B-1 and lifecycle-round-one quarantine implementation closure
Decision/Output: User asked to discuss and close the reviewed gaps. Consumer trace established the active M15 engine scoring gate trains on FM-025 (and proximity alias). Owner clarified: "Research context/Map B only; preserve and record frozen engine inputs (Recommended)". Recorded as S0-D in the source decisions page, now 10 accepted decisions. Added lifecycle_profiles.py: SE-1 uses canonical sweep-anchor geometry for all four earlier stages; causal full-14-TR decision ATR; 96 observed M15 bars; stop first; canonical overlap/cost/swap; counts-only output. B-1 is an explicit target-bound matched-risk all-bar benchmark with execution_equivalent=false; same-ruler comparison remains strict. Added lifecycle_round1 input profile and projected Map-B view excluding nine FMs plus dependency descendants; original engine vector untouched, trained input order/registry hash recorded. Research policy JSON pins accepted b26a2a9b base and three-parameter grid; stage-3 approval gate remains. 130 scoped synthetic tests passed; all eight required check files passed. Whole-tree completion blocked by unrelated governed edits. S0-C committed checkpoint still pending; no unrelated changes staged/committed; no stage-1 market replay, threshold scoring or GPU work. Updated source decision page and historical stage-0 note; published v3 SHA remains 9724f5b92f0e1bc2e4c3a6dd1b3787f4cd310443306266a004b9d185393f8a2b.
Belief Update / ROI / Goal: The three implementation gaps are closed without changing the frozen engine baseline or pretending B-1 is identical execution. Parent lifecycle calibration remains gated by the accepted commit prerequisite and subsequent CPU reference/frequency stages.
Open Questions: None for the clarified quarantine scope. S0-C checkpoint remains pending in the mixed working tree.
Next Step: Establish the scoped committed checkpoint before stage-1 deterministic baseline replay; do not treat these synthetic checks as market or economic validation.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30T10:27:29+05:30
Topic: Corrected seven-window FM input rebuild and fixed-model combination refit
Decision/Output: User requested next step after FM reference repairs. Completed EVERY_BAR barrier-reference rebuild on the current V4 seven frozen train windows via canonical study envelope, clock-admitted CandleLoader, FeaturePipeline, scale_free_frame, every_bar_rows, component cost/swap, and input_selection.combine. New aggregate run 20261130T045029Z-fmfix-combine. 89,264 raw rows; 3,154 rows had no admitted FM observation and were excluded from fitting under an outcome-independent policy frozen before the first model fit. Raw labels retained. Initial driver stopped before fitting; five completed raw runs reused after source/artifact hash verification; final driver completed all seven. 86,110 eligible rows, 102 FM columns globally, 76 tests, 7 BH survivors at q=.10; only 2 positive selected-minus-rest differences, only 1 also positive selected net mean: M15 SHORT ridge horizon16, n857, +.007208R versus rest -.166905R; selected mean positive 5/7 windows, above cell baseline 6/7 (descriptive). All 35 purge overlap checks passed; source/config/data and artifact hashes unchanged/verified. Required research-execution checks passed. Whole-tree completion BLOCKED by unrelated governed edits. No historical CRT events reused as new engine results; no reserved-holdout source spec, claim/evaluation, lifecycle grid, payout ranking or GPU execution. The corpus SSOT can read/hash full backing bytes internally before filtering; no holdout rows entered analysis. V4 warmup/corpus, exit/cost, eligibility and purge differences prevent causal FM-only before/after attribution. Outputs: fm_rebuild_report.html, JSON, all tests/survivors/eligibility/window CSVs and 26MB reproduction ZIP in workspace outputs.
Belief Update / ROI / Goal: The corrected fixed-model study supplies regenerated research inputs but no convincing profitable lifecycle region. Statistical separation from a losing control group is not sufficient; the only positive mean is tiny. Parent lifecycle calibration remains OPEN.
Open Questions: Full-engine matched reference and lifecycle frequency gate remain separate; W1 prior-day re-enablement and FM-325 source admission remain excluded.
Next Step: Replay current lifecycle baseline twice with explicit full-engine contracts, then the accepted counts-only frequency gate before threshold scoring.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30T08:48:04+05:30
Topic: FM reference repairs and unavailable input exclusions
Decision/Output: Implemented user-selected dependency 1. FM-025 declaration v3 now names the existing prior-bar ACTIVE swing book (no BOS); numeric producer unchanged. Breaker scan now starts after structural confirmation (break_pos+1), correcting FM-077/099/254; declarations revised to v3/v2/v2 and price-unit ATR/unavailable policy clarified. W1 FM-079/080/256/257 excluded from research admission with D1_REFERENCE_UNAVAILABLE; raw W1 day columns are not certified. FM-325 excluded on all stack timeframes with QUOTE_SPREAD_NOT_ADMITTED, even if populated. Exclusion reasons visible in frame/window metadata. Updated stale invalid-ATR test to the existing NaN contract; no helper arithmetic change. Final targeted regression set: 88 passed. All eight required check files passed through validate-completion after refreshing two feature-pipeline file pins with unchanged producer ASTs. Whole-tree completion BLOCKED solely by pre-existing unrelated governed changes. All 31 saved-frame admission maps checked: 102 inputs M15/H1/H4/D1, 98 W1. Historical values and scores not rebuilt. Active-model descriptive row synchronized, no activation or production parameter changes.
Belief Update / ROI / Goal: Goal remains defensible lifecycle profit calibration. This closes the listed source-reference/admission prerequisite in scope; it does not establish an economic edge or validate the remaining entire FM universe.
Open Questions: Re-enabling W1 daily references requires a separately clock-reviewed closed-D1 feed; FM-325 requires admitted same-bar quote spread. Shared-tree gate remains blocked outside this change.
Next Step: Regenerate feature inputs under corrected breaker/admission semantics and refit combinations, then use fresh actual-cohort comparison contracts.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30T08:09:37+05:30
Topic: FM binding defects and comparable entry/exit semantics
Decision/Output: Corrected ontology-owned transport resolution in research.study.input_selection; rejects noncurrent normalization/sweep profiles and excludes legacy FM-061 under E01. Exactly 13 old identities removed in all 31 saved audit frames (116 to 103). Added research.study.comparison_contract freeze_contract/require_comparable: version-pinned approval-bar-close, sweep-extreme, TP2-only, canonical full-engine versus separate fixed-ATR barrier scope; explicit cohort, cost/config/source fingerprints; 12 lifecycle numeric fields may vary. Guard is an explicit API for future experiment wiring, not proof of actual execution. Final targeted tests 32 passed; broader input_selection 17 passed, 1 failed on unchanged purge expectation 17 versus 16. Eight required test files passed through construction completion validator; whole-tree completion blocked by unrelated existing governed changes. Historical outputs and profit scores not rebuilt. No GPU or profit run.
Belief Update / ROI / Goal: Binding correctness is necessary before lifecycle profit calibration; 103 bound identities are not blanket formula certification. Parent profit research remains OPEN.
Open Questions: Separate FM-025/breaker/W1-reference defects, experiment wiring and source-score regeneration remain unresolved.
Next Step: Resolve or quarantine remaining audited defects, regenerate inputs and refit; wire frozen comparison guard into lifecycle replay before any ranking.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30 01:45 (IST)
Topic: Agent code review of all changed src/ code (also covers the earlier unlogged review turns)
Decision/Output: Read-only review of branch semanticos_impl vs origin/HEAD. (1) Earlier /code-review of the uncommitted chart/server diff: 7 findings, 4 fixed, 3 skipped. (2) src/research trial, 4 agents, 307 files: 35 findings (21 important), ~1.73M agent tokens. (3) Rest of src/, 8 agents, 496 files: 90 findings (71 important, 5 pre-existing, 14 nit), ~3.80M tokens. All 125 saved in docs/analysis/src_code_review_20261130/ (README.md + findings.json). Verdicts are agents' own except those marked re-checked. Five slices hit the 12-finding cap; coverage partial in several (changed hunks only; some files unread). Nothing fixed or committed. Security: control_plane/server.py serves files outside ui_kits via '..' (reproduced with ACTIVE_VERSION) and approves cross-origin preflight (reproduced; no POST sent). Process deviation: before a mid-run rule, agents imported repo modules; two (R5, R6) saw the loader log that .env was loaded in their process; others unverified. Agents report no .env open/print/search and no secret values in output. Import-time writes under logs/ not checked. docs/governance/build_manifests/CH-research-audit-repairs-20261130.impact.json appeared during reporting, not written by this session; left alone. No task HTML artifact (7.5) for the review.
Belief Update / ROI / Goal: Goal: trustworthy runtime and research results. Belief: branch has serious defects in governance gates, config handling and the control plane. Knowledge ROI: high. Action: fix security and active-config/promotion items before relying on dashboard runs or promoting; reproduce each finding before fixing.
Open Questions: fix order; rest of branch outside src/ unreviewed.
Next Step: user chooses what to fix.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-20T16:05:00+05:30
Topic: Governance green floor made runnable on Linux CI (owner: "fix those")
Decision/Output: Floor on a CI-equivalent checkout went from 13 failures (3.10) to 1 (3.12). Causes, verified at source: (1) ast_sha256 pins in market_ontology.yaml match only Python 3.12 (owner venv 3.12.10) -> CI python 3.12; corpus_read_lint also differs on 3.10. (2) file sha256 pins taken from CRLF bytes on the Windows checkout: 79 decision-chain producer pins (11 files), 29 F-083 sealed artifacts, 46 archive copies; every one equals the CRLF form of the tracked LF blob -> `.gitattributes text eol=crlf` for exactly those paths, no recorded hash edited. (3) session log rotated (keep 20). (4) geometry census regenerated; 3 F-148 live_scan.py derivations adjudicated in geometry_adjudication_overrides.json. (5) claude-operating-details link README.md -> readme.md (case). (6) F-064 Evidence cites tracked sources (corpus CSV is gitignored); conclusion unchanged. (7) semantic_grounding._contained_repo_path rejects Windows drive/UNC anchors on every platform. (8) R4 model-artifact test and select_window slice test skip only when the gitignored local store is absent.
Belief Update / ROI / Goal: Goal: a CI gate that enforces something. Belief: most "hash drift" here was line endings, not content change; CRLF must be ruled out before a mismatch is called real. Knowledge ROI: high (stops false drift alarms).
Open Questions: 9 archive copies match no line-ending form of their recorded sha256_before (bytes changed at commit, likely mixed endings); owner choosing between a correction row type, leaving red, or restoring bytes from the Windows PC.
Next Step: Owner decision on the 9 archive rows; then CI green on the PR.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-20T20:45:00+05:30
Topic: Archive ledger `rehash` action for 9 unreproducible archive copies (owner chose option A)
Decision/Output: src/governance/archive_manifest.py gains action `rehash`: an appended, reasoned row re-binds an archive copy to its committed bytes; the original row stays and its mismatch becomes a warning. A rehash row must name an earlier archive-copy row, carry sha256_before and a reason, and its own hash must verify; it cannot track a stray file. 9 rows appended across 7 MANIFEST.csv files; ARCHIVE_INDEX.md entry added. 4 new synthetic tests; tests/governance/test_archive_manifests.py 16 passed.
Belief Update / ROI / Goal: none (governance mechanics; no finding or conclusion changed).
Open Questions: none.
Next Step: CI green on PR #5; owner review.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-21T01:50:00+05:30
Topic: TradingEngine research joined to TradeHlt decisions, shadow only (owner: "Shadow log only", 2026-12-20)
Decision/Output: New src/research/external_research_shadow.py (python -m research.external_research_shadow): reads TradingEngine xauusd_research_asof/v1 lines and a trades.csv (via governance.identity_chain.read_trades_csv) or signal_audit.jsonl, attaches the latest research line with as_of <= row timestamp (server clock -> UTC via explicit --server-utc-offset), statuses matched/none_before/stale/not_accepted, agrees vs trade direction; writes research_shadow/v1 JSONL + exploratory summary. Imported by nothing in src/ (test-enforced). schemas.md 9.23 added. Impact manifest CH-external-research-shadow-20261220 (TRACE_OBSERVATION_JOIN, closest class; APPROVED). 15 new tests pass. Real-data check on XAUUSD week 2026-10-12 (H4 research from TradingEngine sweep, every M15 bar as a decision row): 448/460 matched, 12 none_before (first H4 not closed yet), 0 rows used research with as_of after the decision.
Belief Update / ROI / Goal: Goal: learn whether external LLM research adds edge before it gets any authority. Belief: unchanged; no economic result yet (fake LLM, one week). Knowledge ROI: medium (measurement plumbing). Action: run a real Gemini sweep over a multi-week window on the owner PC, then join to a real backtest trades.csv.
Open Questions: Pre-existing reds on this checkout, unchanged by this change: test_crt_construction_trace_envelope::test_resolver_envelope_populated_against_the_real_resolver and test_archive_manifests::test_repository_archive_ledger_is_clean. No completion manifest written while they are red.
Next Step: Owner review of the PR; real sweep + join on the trading PC.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-20T22:10Z
Topic: Account D firm-rule replay fixes (opt-in firm_legal TrialPolicy) and payout money view, from the FundedNext Stellar 2-Step code review
Decision/Output: Owner picked "Fixes plus money view" (2026-12-20). core.firm_rules: TrialPolicy + LEGACY_POLICY (default, every existing caller unchanged); firm_legal policy in configs/research/accounts/account_d_stellar_2step_6k.json trial_policies: FN-01 target lock with 0.01-lot fillers on the next open firm days, FN-02 size down to min($90, daily room, floor room) and STUCK below $30, FN-03 overlapping trades' open loss summed and their stops counted at admission, FN-07 daily breach only when the loss exceeds $300. FN-06: PayoutRules.option (21_days / three_day / on_demand, phases.funded.payout_options) and the money view in payout_goal (phases.money: $59.99 fee, refunded with the first reward; expected_net_per_attempt_usd). Equation rows C0.7 and C8d.6 added. Impact manifest CH-firm-trial-policy-money-20261220 (RUNTIME_DECISION_PATH_CHANGE, as 20261114-firm-goal-row-day-gate; APPROVED). 21 new tests; 72 firm/stack tests pass on Python 3.12. Rules snapshot and review report: project files fundednext_review/ (FundedNext help 17255124 page dated 2026-10-02, blog 2026-10-15).
Belief Update / ROI / Goal: Goal: know whether any candidate can pass account D and pay. Belief: the legacy replay understated pass rates (it gave back early passes and froze accounts near the floor, the funnel's main "stuck" failure), but this changes the yardstick, not the edge (CRT net about -0.019R vs about +0.19R needed). Knowledge ROI: medium. Action: re-run the account D funnel under firm_legal with each candidate AND its zero-edge twin; compare only within the same policy.
Open Questions: Filler cost -$0.50 and min_risk $30 are ASSUMED. FN-04 (funded 40% news rule) and FN-05 (funded 3% open-risk cap) not built: need a high-impact calendar source. FN-08 server DST rule unverified. Pre-existing reds on this checkout, unchanged: tests/test_equation_citation_pins.py (context_attribution.py:476 pin), 18 errors in test_fusion_veto_lifecycle / test_backtest_admission_trace (data/mt5 window CSV missing in the cloud container). No completion manifest written while they are red. Task HTML artifact / atlas index entry not created in this change.
Next Step: Owner review of the PR; then the firm_legal funnel re-run on the trading PC.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-21T04:45Z
Topic: firm_legal funnel re-run result and loss-overshoot margin in firm_legal sizing
Decision/Output: Funnel re-run on the owner PC (1,000 worlds, seed 7, ideas256_pool.parquet 2,916 rows, commit 386d7ca1, TradingEngine .venv 3.12.10): legacy CRT row reproduces the 2026-11-28 funnel (p1 0.455, funded 0.241, paid 0.127). CRT paid legacy 0.127 / firm_legal 0.143 / firm_legal+on_demand 0.104 vs zero-edge twin 0.139 / 0.154 / 0.119: no edge; the lift is the rules. CRT breaches 0.136 -> 0.264 under firm_legal (twin 0.136 -> 0.084). Owner 'add it': TrialPolicy.loss_overshoot_multiple (firm_legal 1.25, legacy 1.0); size-down policies size every trade to min(stop, daily room / k, floor room / k). Script docs/analysis/account_d_firm_legal_20261221/funnel_firm_legal.py added. Manifest CH-firm-trial-policy-margin-20261221. 75 firm/stack tests pass on 3.12.
Belief Update / ROI / Goal: Goal: know whether any candidate can pass account D and pay. Belief: CRT carries no edge on account D under either replay; net $ per account is positive even at zero edge because loss is capped at the fee, so it is not evidence. Knowledge ROI: high (closes the "replay was the problem" question). Action: re-run firm_legal rows with the margin; then look for edge, not rules.
Open Questions: 1.25 ASSUMED until the pool's loss tail is measured. Training windows only, in-sample.
Next Step: Owner review of the PR; re-run the funnel with the margin on the owner PC.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-21T05:05Z
Topic: CORRECTION - firm_legal breach doubling was float error; limits now compared in cents
Decision/Output: Margin re-run (1,000 worlds, commit bec635ff): CRT firm_legal breach 0.264 -> 0.062, stuck 0.718 -> 0.919, paid 0.143 unchanged vs twin 0.161. Diagnosis on 400 worlds with no margin: 64 of 69 overall breaches over by < $0.000001; margin 1.000001 leaves 5. So the cause was a sized stop landing exactly on the floor, not loss overshoot. firm_legal (daily_limit_strict) now compares both limits in whole cents. Loss tail: CRT 530 losers, 4 > 1.0x budget, 1 > 1.25x (max 3.95x, Fri-Sun hold); RANDOM 698 losers, 3 > 1.25x (max 4.85x). Largest losses are weekend holds. Equation row C8d.6 corrected at source.
Belief Update / ROI / Goal: Goal: account D. Belief: CRT has no edge under any replay (paid below its zero-edge twin by 1-2 points); the replay is no longer the bottleneck. Knowledge ROI: medium. Action: stop tuning firm rules; next lead is the weekend-hold tail (exit or skip before the weekend), as a tail trim, not an edge.
Open Questions: Re-run with the cent comparison not yet done.
Next Step: Push to PR #8; re-run the firm_legal rows.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-21T06:00Z
Topic: Account D strategy review (second pass): lot-step floor fix and one_at_a_time ordering/refusal
Decision/Output: TradingEngine review tool (branch claude/project-thread-0dzk5z, 800323d) run on the owner PC against TradeHlt 60818af8: Gemini answered Q6-Q8 (quota then exhausted), 9 findings verified at source. CONFIRMED DEFECT: floor_to_lot_step floored exact grid multiples one step low (0.29 -> 0.28; 125 of 1,000 sizes 0.01..10.00), so mt5_demo rejected valid volumes and UltronRiskGate trimmed hints; fixed by rounding the quotient to 9 decimals before the floor. one_at_a_time now stable-sorts by entry_ts and raises on missing times (current callers sort; pool has no missing exits, so recorded results are unchanged). Not defects: sizing ignores stop cost (callers add it), stack_pooled key mismatch, Candidate missing @dataclass. Probes (400 worlds, firm_legal): paid 18% at 0 edge, 38% at +0.10R, 58% at +0.20R (CRT -0.019R); weekend holds 24 trades avg -0.42R (look-ahead in the skip test); FundedNext 0.0016% commission shifts about 0.005R; best stop band +0.16R/167 trades is within multiple-testing noise. Owner approved both fixes (decision card 2026-12-21). Manifest CH-lot-step-and-one-at-a-time-20261221 (APPROVED).
Belief Update / ROI / Goal: Goal: account D. Belief: the code bugs found do not explain CRT's missing edge; entry/stop/target logic (Q1-Q5) is not reviewed yet. Knowledge ROI: medium. Action: review Q1-Q5 after the Gemini quota resets.
Open Questions: Backtests sized through size_trade_lots may differ by one step on exact multiples; not re-run.
Next Step: Owner review of the PR; Gemini Q1-Q5 run.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-21T08:10Z
Topic: Close remaining security and promotion findings from the 2026-11-30 src code review
Decision/Output: Re-checked against fc569a05: CORS (#21), /ui_kits traversal (#22) and partial-instrument re-validation (#41) were already fixed (CH-20261130-*). Fixed now (CH-20261221-control-plane-security-promotion): /files glob refuses '..', drive and absolute patterns and symlinks out of the repo (request_guard.glob_files); token/api_key/password/secret fields redacted from requests.log; instrument labels reduced to [A-Z0-9_-] (FRC-003); monitor_history and run-trace manifests contained (FRC-169, FRC-157); promote_v2.py passes csv_paths, compares PROMOTED and exits 1 on failure, and promote_from_report refuses the multi-strategy marker instead of writing it over every CRT param (#39); dashboard Gaussian promote goes through GaussianModelRegistry.promote_gaussian so __active__[instrument] moves and the quality guards apply (#15); _promote_registry leaves _meta alone (FRC-119); promotion.manager command forwards --data-dir/--instruments to from-report and requires --checkpoint/--report per subcommand (FRC-089, FRC-092); agent promotion tool resolves csv_paths from a required instruments arg (FRC-044). Seven strict xfails removed.
Belief Update / ROI / Goal: Goal: safe control plane and a working promotion path. Belief: the promotion path still fails closed on the stale promotion_base_version (by design, CH-20261130-promotion-stale-base). Knowledge ROI: low. Action: owner review.
Open Questions: Should multi-strategy reports ever reach configs/production? Mutating routes still rely on Host/Origin checks, not a token.
Next Step: Owner review of the PR into semanticos_impl.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-21T10:50Z
Topic: Missed-trade fixes: fusion credits the confirmed CRT sweep; EXPANSION TTL so stuck setups stop blanking days (candidate config only)
Decision/Output: Owner: "FIX THESE". engine_runner.crt_sweep_evidence (execution_bar legacy default | crt_setup), backtest_v2 passes context crt_setup (sweep_detected, double_sweep, candles_since_sweep from the CRT sweep event). New candidate config v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_setupfix_2026_12 = active + crt_sweep_evidence=crt_setup + EXPANSION TTL 495 bars/124 h -> 32 bars/8 h. ACTIVE_VERSION unchanged. Tests: tests/test_engine_runner_crt_sweep_evidence.py. Citation lines updated (entry-exit-map.md, scoring-engines.md). Manifest CH-crt-setup-sweep-and-expansion-ttl-20261221.
Belief Update / ROI / Goal: Goal: account D. Belief: on a synthetic 4-week tape of 20 designed setups the candidate takes 5 trades vs 3, refuses 0 vs 3, and no day is blanked (4 expansions expire); account D phase 1 passes (was $4.49 short). On real XAUUSD 2026-10-30..11-20 it reaches 3 retests vs 0 but all are off-session, so 0 trades either way. More trades is not more edge. Knowledge ROI: medium. Action: measure the candidate on the 2-year corpus against the zero-edge twin before any promotion.
Open Questions: Is 8 h the right TTL? Should live_engine_hook also pass crt_setup?
Next Step: 2-year corpus run on the PC, old vs candidate vs zero-edge twin.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-21T16:00Z
Topic: PR 10 candidate tested on the full XAUUSD M15 file; 8 h EXPANSION TTL dropped (owner decision)
Decision/Output: Runs on XAUUSD M15 2023-05-01..2026-11-20 (84,390 bars), $90 risk, Account D replay (firm_legal, full-period starts) vs zero-edge twin. Active: 32 trades +0.083 R (3/24 vs twin 3/24). Fusion fix only: 40 trades +0.095 R (4/28 vs 4/28), all 32 active trades unchanged + 8 new (+1.14 R). Fusion + 8 h TTL: 39 trades -0.188 R (2/29 vs 4/29); TTL removed 13 late-retest trades worth +7.89 R. TTL + hours filter off: 83 trades -0.228 R (0/60 vs 19/60); Asia n11 -0.50 R, other hours n33 -0.19 R. Owner picked "Fusion fix only": candidate config now differs from active only by engine_runner.crt_sweep_evidence=crt_setup.
Belief Update / ROI / Goal: Goal: account D. Belief: the fusion fix recovers setups without harming existing trades; the 8 h TTL destroys late winners; the London/NY filter is supported (weakly). No variant has an edge (t < 2, Account D = twin). Knowledge ROI: high (stopped a harmful change). Action: keep fusion fix as candidate; do not promote on this evidence.
Open Questions: Is a longer TTL (24-48 h) neutral on real data while still clearing synthetic jams?
Next Step: Owner review of PR 10.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-21T17:30Z
Topic: corpus_store Parquet cache integrity (fixes ported back from the TradingEngine CandleStore review)
Decision/Output: Owner picked "the candle storage fixes". CH-corpus-store-cache-integrity-20261221: manifest 3.0 pins the Parquet payload (cache.size always, cache.sha256 under strict) so a replaced/truncated Parquet is STALE; Parquet + manifest written via temp file + os.replace (manifest last = commit point); timestamp column is timestamp[us, tz=UTC] on disk, still served as naive UTC Candle stamps; tz-aware read bounds converted to UTC; read() docstring now states the end-inclusive window the code and tests already used (DOC_DRIFT). AdmittedCorpus/load() untouched. Tests: tests/data_ingestion/test_corpus_store_cache_integrity.py (9, synthetic corpus, no real data needed).
Belief Update / ROI / Goal: Goal: trustworthy candle reads for research windows. Belief: the cache could serve a Parquet file it never vouched for; now it cannot. Knowledge ROI: low (mechanics). Action: rebuild existing caches once (ensure_fresh does it).
Open Questions: Spread is still dropped and reads load the whole table; neither was asked for.
Next Step: Owner review; on the PC run tests/test_corpus_store.py against the real corpus.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-21T17:45Z
Topic: Optional MLflow copy of auto-tuner checkpoints so tuning runs can be compared
Decision/Output: Owner picked "MLflow for parameter searches ... an optional copy". CH-tuner-mlflow-mirror-20261221: src/utils/mlflow_mirror.py reads a checkpoint JSON (TunerResult list, multi or single shape) and writes parent run (keyed by checkpoint sha256; best params/score, trial_score curve) + one child per trial (params, score, flattened numeric metrics, per-instrument score/metrics; -999 trials FAILED without score). Same bytes twice = no-op; grown checkpoint = new parent; crash-left partial parent replaced. CLI scripts/training/mlflow_mirror_tuner.py (SCR-550), extra tradelatest[mlflow], default store sqlite results/mlflow/mlflow.db. Tests: tests/test_mlflow_mirror.py (8).
Belief Update / ROI / Goal: Goal: compare tuning sessions side by side. Belief: checkpoint JSON is the right source (live_log has no session id). The MLflow store is a disposable projection like parquet_store, so the no-database rule holds. Knowledge ROI: low (tooling). Action: mirror the PC's existing results/tuner checkpoints.
Open Questions: Should the tuners call the mirror automatically at each checkpoint (opt-in flag)?
Next Step: Owner runs the CLI on a real checkpoint and opens mlflow ui.
---
