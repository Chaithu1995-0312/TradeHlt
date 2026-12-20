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
Date: 2026-11-30 01:45 (IST)
Topic: Agent code review of all changed src/ code (also covers the earlier unlogged review turns)
Decision/Output: Read-only review of branch semanticos_impl vs origin/HEAD. (1) Earlier /code-review of the uncommitted chart/server diff: 7 findings, 4 fixed, 3 skipped. (2) src/research trial, 4 agents, 307 files: 35 findings (21 important), ~1.73M agent tokens. (3) Rest of src/, 8 agents, 496 files: 90 findings (71 important, 5 pre-existing, 14 nit), ~3.80M tokens. All 125 saved in docs/analysis/src_code_review_20261130/ (README.md + findings.json). Verdicts are agents' own except those marked re-checked. Five slices hit the 12-finding cap; coverage partial in several (changed hunks only; some files unread). Nothing fixed or committed. Security: control_plane/server.py serves files outside ui_kits via '..' (reproduced with ACTIVE_VERSION) and approves cross-origin preflight (reproduced; no POST sent). Process deviation: before a mid-run rule, agents imported repo modules; two (R5, R6) saw the loader log that .env was loaded in their process; others unverified. Agents report no .env open/print/search and no secret values in output. Import-time writes under logs/ not checked. docs/governance/build_manifests/CH-research-audit-repairs-20261130.impact.json appeared during reporting, not written by this session; left alone. No task HTML artifact (7.5) for the review.
Belief Update / ROI / Goal: Goal: trustworthy runtime and research results. Belief: branch has serious defects in governance gates, config handling and the control plane. Knowledge ROI: high. Action: fix security and active-config/promotion items before relying on dashboard runs or promoting; reproduce each finding before fixing.
Open Questions: fix order; rest of branch outside src/ unreviewed.
Next Step: user chooses what to fix.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Backend start/stop/restart bat files; 8787 server restarted
Decision/Output: `ui_kits/server/server.ps1` gains `Restart` action and a `Stop-Backend` helper (stops the listener and its venv-launcher parent if it is control_plane.server, waits up to 15 s for port 8787 to free). New `ui_kits/server/start-backend.bat` / `stop-backend.bat` / `restart-backend.bat` (CRLF, -NoBrowser). Existing start.bat/stop.bat unchanged. Ran restart-backend.bat: stopped old server, new PID 29520, dashboard ready. `/api/chart_series` for study run 20261126T124428Z-40d2aa H4: ok, 392 bars, 4 trades, 13 gap bands.
Belief Update / ROI / Goal: none (pure mechanics).
Open Questions: none.
Next Step: commit when asked.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Fixed the two important review findings (study-run integrity REJECT; restart with two servers on 8787)
Decision/Output: `src/charts/chart_api.py · _integrity_cached` takes `saved_run_verified` (positional; True only when the run's recorded corpus sha256 already matched, line ~380). Then validate_dataset runs with bar_minutes=15 and cfg_override {"enforce_path_consistency": False}: only the path/filename rule is skipped, every data check runs, and a warning says so; separate cache entry. Study run 20261126T124428Z-40d2aa H4 integrity REJECT -> WARN (65 gaps, 11 missing candles, plus the skip note). `ui_kits/server/server.ps1 · Stop-Backend` now finds every `control_plane.server --port 8787` process by command line (Windows let a second server bind 8787 and Get-NetTCPConnection listed only one; reproduced live), asserts any listener first, stops all, waits for port + processes gone; Stop/Restart also act when only processes exist. Live: restart with two servers running stopped 4 processes, started 1; stop twice + start OK. Tests: 7 new synthetic tests in tests/charts/test_chart_api.py; tests/charts + test_chart_series 156 passed + same 3 pre-existing line-56 failures; flow_review files using the _integrity_cached stub 2 passed, 26 xfailed. Skipped review nits: private _TF_MINUTES import, no task HTML artifact, no construction-protocol manifest.
Belief Update / ROI / Goal: none (pure mechanics).
Open Questions: none.
Next Step: commit when asked.
---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Closed the two control-plane security holes from the src/ review (CH-20261130-control-plane-access)
Decision/Output: User chose dashboard security. New src/control_plane/request_guard.py: every GET/POST/OPTIONS needs a loopback Host, and any Origin must be loopback on the server port (null and file:// refused); /ui_kits/ must resolve inside ui_kits. server.py wired, wildcard CORS removed. New tests/control_plane/test_request_guard.py passes. Docs: control-plane.md Access Rules, entry-exit-map.md line citations. Backend restarted (no running jobs) and verified live: traversal 404, foreign preflight/POST/Host 403, both UI pages load with no console errors. Four tests fail: test_paper_daily_limit_uses_isolated_risk_state (failed before the edit) and three command-list/doc-alignment tests this change does not touch. Completion validator BLOCKED on undeclared src/ changes in the shared tree. Geometry census freshness check was still running when this was written. Not committed. Page: HtmlArtifacts/control_plane_access_fix_20261130.html (indexed in system_flow_atlas.html). Remaining nit: operations token reaches requests.log.
Belief Update / ROI / Goal: Goal: safe local control plane. Belief: same-origin must be enforced by the server, since a text/plain POST skips CORS preflight. Knowledge ROI: medium. Action: next fix candidate is dashboard config overrides and promotion base.
Open Questions: commit; whether any file:// or LAN use existed that now gets 403.
Next Step: user decides on config and promotion fixes.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 23:50 (IST)
Topic: Chart gap bands now use the displayed timeframe's bar length
Decision/Output: `src/charts/chart_api.py · _gap_bands_for` (new) looks up bar minutes from `data_ingestion.dataset_integrity._TF_MINUTES` (same table corpus_gate imports; no new copy) and calls `_find_gap_bands`; MN1 (no fixed length) returns none. chart_payload uses it. Study run 20261126T124428Z-40d2aa: H4 bands 391 -> 13 (weekends, 3120 min); D1 13; W1/MN1 0. New synthetic test `test_gap_bands_use_the_displayed_timeframe_cadence`; tests/charts/test_chart_api.py 10 passed; tests/charts + test_chart_series 149 passed + same 3 pre-existing line-56 failures. No topic/citation doc covers gap bands.
Belief Update / ROI / Goal: none (pure mechanics).
Open Questions: dataset_integrity REJECT badge for results/ study inputs still open.
Next Step: restart the 8787 server to load both chart fixes.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 23:35 (IST)
Topic: Saved study-run charts failed with "saved run corpus is outside the repository data directory"
Decision/Output: `src/charts/chart_api.py · _saved_chart_corpus` accepted only `data/`; timeframe-stack study runs record their window corpus under `results/studies/<id>/inputs/`. Allowed roots widened to `data/` + `results/` (still repo-confined, .csv, file must exist; chart_payload still rejects on corpus sha mismatch). Direct call for run_20261126_124606 (study 20261126T124428Z-40d2aa) H4: ok, 392 bars, 4 trades. tests/charts: 109 passed, 3 failed — all at line 56 (no-ssot branch, test fakes lack `.instrument`), untouched code, pre-existing. Running 8787 server not restarted (not mine). Not fixed, reported: `_find_gap_bands` uses bar_minutes=15 on every timeframe (H4 -> 391 bands / 392 bars); dataset_integrity still shows REJECT for non-`data/` paths (its own canonical-roots rule). No topic/citation doc cites these lines (checked by grep: none). No HTML artifact for this one-function fix.
Belief Update / ROI / Goal: none (pure mechanics).
Open Questions: fix gap-band bar size per timeframe? should dataset_integrity accept study inputs?
Next Step: restart the 8787 control-plane server to load the fix.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: One-shot test of the pre-registered H4 with-trend swing turn on 2023-04-30..2024-11-19 -> FAIL (F-144)
Decision/Output: swing_trend_oos.py ran once, rule unchanged. 2,424 H4 bars, median ATR $9.7. With-trend n 39, 2R 0.231, -0.034 +/-0.206R; random +0.045 +/-0.020R; diff -0.08 +/-0.21R (-0.38 errors) -> FAIL. Against-trend +0.331 +/-0.197R (sign flipped vs train). Recorded F-144 (index row + section) in docs/current-findings.md; scripts + logs copied to docs/analysis/swing_trend_oos_20261129/; artifact v15.
Belief Update / ROI / Goal: Goal: an entry edge for account D. Belief: swing rhythm/trend-turn rules are chance; the train gap was noise. Knowledge ROI: medium (cheap kill, 2023-24 bars spent for this family only). Action: stop swing-rhythm rules; do not retune theta.
Open Questions: CRT EXECUTION holdout test vs price zones; commit the cost-rules version; D vs F.
Next Step: owner picks one open decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Trace one long trade step by step in the latest engine run with trades
Decision/Output: Latest engine backtest (run_20261120_122143, active version) had 0 trades. Used the latest study engine run instead: run_20261126_124606 (timeframe_stack 20261126T124428Z-40d2aa, M15, window 2026-05-20..08-19, 4 trades). Traced CRT-0002 LONG: sweep 06-08 22:15 @4322.81 -> displacement 06-09 01:15 (body 0.735, close 4335.50) -> expansion 02:30 -> retest 07:45 (depth 3.31 <= 3.39) -> approved 08:00 score 0.3955 vs 0.30, LONDON -> entry 4331.69 (fill 4331.865), SL 4321.01 (sweep wick - 0.2 ATR), TP1 4347.71 (1.5R), TP2 4353.04 (2R) -> worst -0.71R at 09:15 -> TP1 and TP2 both touched in the 13:45 bar (high 4363.75) -> +2.0R gross, +1.94R net. Read-only.
Belief Update / ROI / Goal: Goal: show how the engine executes a trade. Belief: unchanged; one winner is an example, not evidence. Observed: the run's input CSV is stamped 3h ahead of engine UTC (broker clock), matching the known clean_labels clock issue; trade row shows reconciliation_status MISMATCH (-4,422.83 INR), not investigated. Knowledge ROI: low. Action: none.
Open Questions: Why reconciliation MISMATCH on CRT-0002 (tax 3,611 INR?) - not investigated.
Next Step: owner choice: Holdout-test EXECUTION or Check price zones.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Owner "Fix" of two items from the CRT-0002 trace (window CSV clock; reconciliation MISMATCH)
Decision/Output: (1) Window CSV 3h ahead = INTENTIONAL SEMANTIC SEPARATION, no change: corpus_window.derive_window writes the parent's SOURCE timestamps (clock contract §13) and the .parent.json sidecar carries the clock; the engine converts on load. My earlier direct pandas read bypassed corpus_store.load. (2) CONFIRMED DEFECT (execution_state_equation.md §13 CR-05 contract "TP2 same-session books exactly its admission estimate"): reconciliation re-taxed booked side at ledger rate 0.312 while firm_balance admission is priced at account rate 0.0 (C8a.5) -> every same-session TP2 MISMATCH by its tax. CH-reconciliation-admission-tax-20261129: evaluate_net_target detail gains tax_rate; TradeRecord.admission_tax_rate; check taxes booked pre-tax at that rate. Equal rates = old result. tests/test_cost_reconciliation.py 20 passed (9.3s, +1 new). Required checks 102 pass / 3 fail, none from this change (scale_free.py census WIP x2; F-142..144 untracked evidence). Real re-run of timeframe_stack 20261126T124428Z-40d2aa M15: same 4 trades, all economic fields identical; CRT-0002 -4422.83 and CRT-0003 -4021.95 MISMATCH -> MATCH 0.00. execution_state_equation.md CR-05 + fields row + real-trade note corrected; cite_pins --repoint moved 47 cites (8 mine in backtest_v2, 39 pre-existing crt_engine_v2 drift); both Equation Monitor pages rebuilt locally (drift 0), not republished. Completion manifest BLOCKED (shared uncommitted tree). Not committed.
Belief Update / ROI / Goal: Goal: trustworthy ledger checks. Belief: the MISMATCH labels on firm_balance runs were a checker defect, not a cost error; booked money and admission agree. Knowledge ROI: medium (removes a false alarm on every winning trade). Action: none further; stored runs keep old labels.
Open Questions: Republish the Equation Monitor pages (4igPTXjUp38LNXNH5VXWZJ, QM6zqUQPTy2WckTYh6NKij)?
Next Step: owner choice: Holdout-test EXECUTION or Check price zones.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Goal status check (owner "Where are we with goal")
Decision/Output: Account D not passable on current evidence: CRT about +0.01R/trade after cost vs about +0.19R needed; entry filters, stack searches F-139..F-143, early exits, H4 swing turns (F-144) all null; tooling ready; holdout unspent. Four untested entry ideas offered; owner picked idea 1 (daily timing flows).
Belief Update / ROI / Goal: Goal: pass account D. Belief: the gap is a missing entry edge, not exits/filters/throughput. Knowledge ROI: high (stops CRT tuning). Action: test a genuinely different entry vs every-bar.
Open Questions: D vs G Instant still open.
Next Step: pre-register idea 1.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Pre-registration TFE-20261129: gold daily-timing-flow entries vs every-bar (owner picked idea 1)
Decision/Output: docs/implementation_plan/timing-flow-entry-prereg-2026-11-29.md (DRAFT). 6 variants = {London open 08:00, LBMA AM 10:30, LBMA PM 15:00 Europe/London} x {WITH, FADE} the 60-min pre-event move; entry at close of the M15 bar ending at the event (IANA DST); outcome = the matching every_bar_M15 row of the 7 V4 stack_search frames runs (same sl_first walk, 1xATR stop, 2xATR TP2, 96 bars, active cost) -> no new walk. Test = F-140 excess vs same-window/direction every-bar mean, day-clustered, window rule, one-at-a-time, 200-rotation null bar (seed 20261129), account D payout. Baseline read: 82,018 rows, net R long -0.090 / short -0.116, cost 0.090R. Task page HtmlArtifacts/timing_flow_entry_20261129.html + atlas index card. Nothing measured; not committed.
Belief Update / ROI / Goal: Goal: pass account D. Belief: every-bar is about -0.10R net, so a useful variant needs about +0.29R excess (about 5 se at n~450). Knowledge ROI: medium-high (cheap, existing rows). Action: wait for owner approval of frozen rules.
Open Questions: Approve rules? Is an M15-only run compliant with the timeframe-stack rule? Scratch slice first or registered script?
Next Step: owner approves -> window-1 scratch slice, then all 7 windows + null.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: TFE-20261129 run: daily-timing-flow entries vs every-bar (owner approved rules; M15 only; tracked throwaway script)
Decision/Output: scripts/research/timing_flow_entry_probe.py (git-tracked probe; manifest with script/input sha256 + commit). Runs results/studies/timing_flow_entry/20261129T044047Z-w1 and 20261129T044115Z-w1to7 (6m22s). Baseline reproduced (long -0.090 / short -0.116); DST ok (LO 06:45 UTC summer 249, 07:45 winter 198). Null bar (10% of best p, 200 rotations, seed 20261129) 0.040. Only LO_WITH passes: n 447, excess +0.152R, p 0.028, window rule ok, net +0.047R/trade, $20 payout share 0.29 vs every-bar long 0.07, 0 breaches; by window +0.34/+0.42/+0.09/+0.23/-0.03/-0.02/+0.03 (2026 windows ~0). AM/PM fix variants nothing. Results in prereg section 9 + task page + atlas card. Not committed; no finding registered.
Belief Update / ROI / Goal: Goal: pass account D. Belief: the London-open hour carried a small with-direction edge in 2024-25 that is gone in 2026 and was never large enough for D (+0.047R vs about +0.19R); fix-time flows are null. Knowledge ROI: medium (first entry idea to beat every-bar at all, but not usable). Action: do not tune LO_WITH post hoc; holdout stays sealed.
Open Questions: Register as F-145? Next idea (US data releases / fade multi-day moves / buy dips) or re-score account type?
Next Step: owner decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Registered F-145 (timing flows) and drafted BTD-20261129 buy-the-dip pre-registration (owner "Register and buying dips in the uptrend")
Decision/Output: docs/current-findings.md: F-145 index row + section (VALIDATED, Likely, revalidate-by 2027-02-27). tests/test_current_findings.py 10 pass / 1 fail: test_findings_evidence_paths_resolve flags F-145's prereg + probe as UNTRACKED (same class as F-142..F-144; clears when committed). Draft docs/implementation_plan/buy-the-dip-uptrend-prereg-2026-11-29.md: 6 variants {D1 close > SMA50, W1 close > SMA20} x first M15 dip of the day >= {0.5, 1.0, 1.5} D1 ATR14 below the 5-day high; long rows of the F-145 every-bar frames; F-145 test + null; trend-only reference separates trend from dip. Task page HtmlArtifacts/buy_the_dip_20261129.html + atlas card. Nothing measured; not committed.
Belief Update / ROI / Goal: Goal: pass account D. Belief: gold's drift is the only consistent directional fact; whether a dip adds anything beyond the trend filter is untested. Knowledge ROI: medium. Action: wait for owner approval.
Open Questions: Approve rules? H4/H1 unused OK? Keep the every-bar exit (M15-ATR stop) or a separate dip-sized-stop test?
Next Step: owner approves -> tracked probe, window-1 slice, then all 7 + null.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: BTD-20261129 run: first dip of the day in a D1/W1 uptrend vs every-bar long (owner approved; H4/H1 unused OK; every-bar exit kept, dip-sized stop = separate test)
Decision/Output: scripts/research/buy_the_dip_probe.py (tracked probe, reuses timing_flow_entry_probe.py). Runs results/studies/buy_the_dip/20261129T051820Z-w1, 20261129T051857Z-w1to7 (3m27s). Checks: baseline -0.090/-0.094 reproduced; no D1/W1 bar read before availability; trend on 67.7% (D) / 78.8% (W). Null bar 0.068. Only D_dip0.5 passes: n 262, excess +0.199R, p 0.034, net +0.134R, 1-at-a-time +0.118, $20 share 0.315 vs every-bar long 0.071. Reference D_trend_first_bar (no dip) equal or better: n 315, excess +0.207, p 0.016, net +0.145. Decode: 62% of D_dip0.5 entries are the 22:00/23:00 UTC day-open bar; every-bar long at 20-21 UTC carries 0.34-0.45R swap cost, flattering day-open entries. Windows 6-7 thin and mixed (+0.35 n17, -0.25 n10). Results in prereg section 9, task page, atlas card. Not committed; no finding registered.
Belief Update / ROI / Goal: Goal: pass account D. Belief: dips add nothing over the D1 trend; the residual signal is long at the day open after a D1 close above SMA50 (about +0.14R net), still short of +0.19R and partly a swap-timing effect in the baseline. Knowledge ROI: medium. Action: no post-hoc tuning; any day-open D1-trend test needs its own pre-registration with a D1-scaled exit and a swap-matched random comparison.
Open Questions: Register as F-146? Pre-register the D1-trend day-open long with a D1-scaled exit, or move to US data releases?
Next Step: owner decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Registered F-146 (buy-the-dip = trend at day open, not dip) and drafted DOT-20261129 day-open D1-trend long pre-registration (owner request)
Decision/Output: docs/current-findings.md F-146 row + section (VALIDATED, Likely). tests/test_current_findings.py 10 pass / 1 fail (F-146 cites 3 untracked files; same class as F-142..F-145, clears on commit). Draft docs/implementation_plan/day-open-d1-trend-long-prereg-2026-11-29.md: long at the first M15 bar of the market day when the last completed D1 close > SMA50; exit 1x D1 ATR14 stop / 2R TP2 / 480 bars via walk_all GEOM_FIXED_ATR with engine_atr = D1 ATR (no new bar loop); swap-matched control = same bar on trend-off days; D = treated minus control net R, 1,000 trend-flag rotations (>= 20 days), PASS p <= 0.05 + treated > 0 + one-at-a-time > 0. One-shot test 2023-07..2024-11-19 (unseen for this family); train windows description only; power low (se about 0.13R). Task page HtmlArtifacts/day_open_trend_20261129.html + atlas card. Nothing measured; not committed.
Belief Update / ROI / Goal: Goal: pass account D. Belief: the F-146 lead is in-sample and partly a swap artifact; only an unseen-period test with a swap-matched control can say if it is real. Knowledge ROI: high (closest lead so far). Action: wait for owner approval.
Open Questions: Approve 2023-07..2024-11 as the one-shot test period, 480-bar horizon, and the primary comparison?
Next Step: owner approves -> tracked probe, slice, train description, one-shot test.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: DOT-20261129 one-shot test: long at day open in a D1 uptrend, D1-sized exit, swap-matched control: FAIL (owner approved test period 2023-07..2024-11, 480 bars, primary comparison)
Decision/Output: scripts/research/day_open_trend_probe.py (tracked; reuses the F-145/F-146 probes; refuses a second test run). Checks: stop = 1.000 x D1 ATR, walk ATR = D1 ATR, D1 reads point-in-time, test horizons end 2024-11-20. TEST (2023-07-09..2024-11-12): treated n 261 net +0.123R (one at a time 65 at +0.084, $20 share 0.046), control n 89 +0.205R, all days +0.144R; D = -0.081R, rotation p 0.63 -> FAIL; goal bar not met. Train description (seen): treated +0.437R, control -0.055R, D +0.49 p 0.065. Mirror short null in both. Results in prereg section 10, task page, atlas card. Not committed; no finding registered.
Belief Update / ROI / Goal: Goal: pass account D. Belief: the F-146 day-open lead was the 2025 uptrend seen through the filter; the D1 trend filter carries nothing on unseen bars. Only gold drift remains (day-open long with D1 exit +0.04R one at a time on 2023-24, +0.16R on 2024-26), below +0.19R. Knowledge ROI: high (closes the most promising lead cleanly). Action: 2023-07..2024-11 spent for day-open D1-trend rules; stop trend-filter variants.
Open Questions: Register as F-147? Next: US data releases, fade multi-day moves, re-score the account type, or stop?
Next Step: owner decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Account D research ledger: all studies with findings and proof paths, added to the RV-216-275 artifact (owner request)
Decision/Output: HtmlArtifacts/rules_216_275_validation_20261127.html retitled "Account D Research Ledger"; new sections: goal status, ledger table F-136..F-146 + PEP/#180/#200/#196-#275/funnel/cost version/states/DOT (question, result, verdict, proof paths), three entry ideas side by side, how to check proofs. Re-checked: pytest stack_search/stack_staged/stack_staged_tree/firm_payout_path/current_findings 33 passed, 1 failed (test_findings_evidence_paths_resolve: F-142..F-146 cite uncommitted files). Probe script sha256 on disk match run manifests (2d46bdaa, 1958eb4f, c6630887; commit 2b87986f). Atlas card updated. Published to the same claude.ai URL.
Belief Update / ROI / Goal: Goal: pass account D. Belief: unchanged; nothing reaches +0.19R on unseen data. Knowledge ROI: medium (one place to audit every claim). Action: flagged that several proofs live only in temp scratch scripts and should be moved into docs/analysis/.
Open Questions: Register DOT as F-147? Move scratch proof scripts into the repo? Next idea or stop?
Next Step: owner decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: F-147 registered (day-open D1-trend one-shot FAIL); account-D scratch proof scripts archived into docs/analysis (owner: yes / yes)
Decision/Output: docs/current-findings.md: F-147 index row + entry (DOT-20261129, D -0.081R, p 0.63, treated 1-at-a-time +0.084R; 2023-07..2024-11 spent for day-open D1-trend rules). docs/analysis/account_d_research_proofs_20261129/: 98 files (scratch .py + .log/.csv/.txt, byte copies) + README.md with sha256 by study and re-run order; parquet/pkl pools not copied (pool scripts rebuild them). Ledger page (rules_216_275_validation_20261127.html) DOT row -> F-147, "at risk" -> "scratch proofs archived", history entry; republished same URL (v17). tests/test_current_findings.py: 10 passed, 1 failed (test_findings_evidence_paths_resolve: F-142..F-147 cite uncommitted files; same known cause).
Belief Update / ROI / Goal: Goal: pass account D. Belief: unchanged; no entry reaches +0.19R on unseen data; only gold drift remains. Knowledge ROI: medium (proofs now durable). Action: next entry idea or stop is the owner's call.
Open Questions: Commit the uncommitted research (F-142..F-147, probes, pre-regs, archive)? Next idea: US data releases, fading multi-day moves, re-scoring the account type, or stop?
Next Step: owner decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Copy of the Account D Research Ledger saved under a clearer name (owner: "Copy")
Decision/Output: HtmlArtifacts/account_d_research_ledger_20261129.html = byte copy of HtmlArtifacts/rules_216_275_validation_20261127.html (v17; cmp identical). The rules_216_275 file stays the living source that is published and indexed; the copy is a snapshot.
Belief Update / ROI / Goal: none (mechanics).
Open Questions: Commit the uncommitted research?
Next Step: owner decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-29 IST
Topic: Governance floor repair before the research commit (owner: "Fix the 12 unrelated failures first")
Decision/Output: Of 13 floor failures, 12 fixed in the working tree (nothing staged): definition pages rebuilt (FM-335/336, this session); data/findings.jsonl re-exported; session log rotated 126->20 (106 archived to docs/analysis/session-log-archive/session-log-2026-11-18_to_2026-11-28.md); 3 probes registered (stubs via script_census on a copy, only those 3 rows added) + overlays for them and for fm_input_selection / timeframe_stack / timeframe_stack_pooled; stale model-path debt row dropped (src/bitnet/_smoke_test.py moved to tests/ in 3edfd52f); corpus-read allowlist re-keyed (5 new UNKNOWN sites checked in source: trades CSV, inputs.csv, every_bar parquet, engine *_trades.csv, test tmp CSV; none read the corpus; 212->212); geometry census: HEAD census + 1 occurrence (scale_free_frame total_wick = upper+lower, FAM-15-F5-TOTALW, MATHEMATICALLY_EQUIVALENT_VARIANT, research-only) with an override record and gate2b re-run (+1 adjudication row). The regenerated census was not used because it pulls in other sessions' untracked scripts. findings evidence paths resolve once the cited files are staged. Remaining: test_decision_chain_source_and_alias_floor, 92 pin errors: 61 file-hash only (function unchanged), 13 function-body changes: crt_engine_v2 compute_soft_confirmation/score_retest (other session, uncommitted), execution_planner._derive_intent (committed 8016b114/d8c486a4), backtest_v2 TradeJournal.on_trade_closed (committed); 5 source-surface hashes (crt_engine_v2 + retest_geometry uncommitted WIP; position_sizing, execution_planner, backtest_v2 committed).
Belief Update / ROI / Goal: Goal: commit F-142..F-147 with their code. Belief: the floor runs on the working tree, so other sessions' uncommitted engine edits keep it red whatever this session commits; the decision-chain pins can only go green by reviewing and re-pinning against that WIP, or by committing it. Knowledge ROI: medium. Action: owner decision.
Open Questions: Re-pin decision-chain hashes against the current tree (incl. other sessions' WIP), or commit that WIP too, or leave the research commit to the non-governed set?
Next Step: owner decision, then the commit.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Research audit repairs
Decision/Output: 34 source fixes and one compatibility correction; 48 final regression/sizing checks passed. Required completion checks passed; validator blocked by unrelated shared-tree edits. No commit.
Belief Update / ROI / Goal: Historical results need a separate impact audit.
Open Questions: Missing historical Sujan ledger; shared-tree completion.
Next Step: Resolve validation scope and audit affected historical artifacts.
---


---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Dashboard backtest overrides and promotion instrument coverage fixed; promotion base awaits decision (CH-20261130-config-promotion-fixes)
Decision/Output: backtest.v2 registry defaults for sweep_age/decay/threshold are now None (were 20/0.10/0.75; active config 40/0.05/0.45); mockApi.js and one cli-matrix.md row synced. promote_from_report requires CSVs for every instruments_tested entry; promote and from-report CLI require every requested instrument (new resolve_csv_paths). tests/governance/test_config_promotion_fixes.py: 8 failed before, 10 passed after. Related and required tests 152 passed, 4 skipped; test_geometry_census.py 41 passed (also closes the earlier freshness check). Backend restarted with no running jobs; live defaults empty. 567 run_manifest.json under results/ scanned: none records both --sweep-age 20 and --threshold 0.75. Completion validator BLOCKED, only on undeclared changes in the shared tree. Behaviour change declared; no finding filed. No config or ACTIVE_VERSION edit, no promotion run, not committed. NOT fixed: promotion base governance.promotion_base_version=v1_multi_2026_03 (against active: drops 18 sections, reverts 21); promote_v2.py mismatch. Page: HtmlArtifacts/config_promotion_fix_20261130.html (indexed).
Belief Update / ROI / Goal: Goal: dashboard runs and promotion use the stated config and evidence. Belief: generic command defaults were a hidden config authority; promotion stays unsafe until the base is decided. Knowledge ROI: high. Action: do not run any promotion before the base decision.
Open Questions: which base promotion should merge onto; retire or repair promote_v2.py.
Next Step: user decides the promotion base.
---


---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Promotion base pointed at today's active version (CH-20261130-promotion-base, user-approved config edit)
Decision/Output: User chose to set governance.promotion_base_version in v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11.json to that version (was v1_multi_2026_03). One line; params and config_hash unchanged; file SHA-256 784a9ba0.. -> b26a2a9b... ACTIVE_VERSION unchanged. Mock promotion in a temp folder with temp log: no section dropped or changed beyond metadata; real registry and log untouched. Promoted copy inherits the same base name, so the setting goes stale at the next version; nothing enforces updating it. Tests: 64 passed, 4 skipped, 2 failed (test_reachability_golden: committed goldens still name v2_htfcrt_2026_08; not regenerated). No reference to the old file hash in results/research_execution JSON (a wider results/ search timed out). Completion manifest BLOCKED. Not committed. Open: promote_v2.py.
Belief Update / ROI / Goal: Goal: promotion keeps the live config intact. Belief: safe for a promotion made now; the same defect returns after any new version. Knowledge ROI: medium. Action: add a stale-base refusal before relying on promotion again.
Open Questions: add the stale-base check; repair or retire promote_v2.py.
Next Step: user decides on the stale-base check.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Stale-base promotion check added (CH-20261130-promotion-stale-base); lifecycle calibration design reviewed against the repo
Decision/Output: (1) User approved a check: promotion is refused unless governance.promotion_base_version equals the target registry's ACTIVE_VERSION, on every entry point. 6 new tests failed before and pass after (16 in the file); related and required tests 90 passed, 4 skipped; test_geometry_census.py 41 passed; temp-folder mock: first promotion succeeded, second refused. Docs, topic, citations and status page updated. Completion manifest written BLOCKED; validator result not yet returned. Not committed. (2) Discussion only, no design file or code: user objective is to calibrate the multi-timeframe lifecycle against profitable entry-SL-TP opportunities. Checked: PyTorch 2.14.0+cpu, CUDA false; src/research/gpu ports the exit walk and runs full CPU engines per candidate (recorded 58-68 s per candidate on 4,013 bars); lifecycle_alignment.py declares barrier-only labels without engine-exit parity; F-086 and F-139..F-143 are close prior negatives (train only, Likely). Not verified: which all-bar labeler is meant, the stated GPU-plan safeguards, the named FM binding defects. Task HTML artifact deferred until the design is confirmed.
Belief Update / ROI / Goal: Goal: a stable profitable lifecycle parameter region. Belief: the new part is varying lifecycle numbers with full replay; trade count and unused history limit it more than GPU speed. Knowledge ROI: high. Action: measure which numbers change trades and how many trades result before any search design.
Open Questions: whether to run that sensitivity check; which FM binding defects are meant; what data stays unseen for the final test.
Next Step: user chooses the first step.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Completion validator result for CH-20261130-promotion-stale-base
Decision/Output: COMPLETION: BLOCKED. The one listed problem is undeclared governed-surface changes in the shared uncommitted tree (earlier changes from this session and other work). A reader thread inside the run also raised UnicodeDecodeError (byte 0x97); the validator still printed its result, and whether that lost any of its input was not checked. Manifest already records BLOCKED; no change.
Belief Update / ROI / Goal: none
Open Questions: measure-first or design-first for the lifecycle calibration study (awaiting user).
Next Step: user chooses.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30T08:09:37+05:30
Topic: FM binding defects and comparable entry/exit semantics
Decision/Output: Corrected ontology-owned transport resolution in research.study.input_selection; rejects noncurrent normalization/sweep profiles and excludes legacy FM-061 under E01. Exactly 13 old identities removed in all 31 saved audit frames (116 to 103). Added research.study.comparison_contract freeze_contract/require_comparable: version-pinned approval-bar-close, sweep-extreme, TP2-only, canonical full-engine versus separate fixed-ATR barrier scope; explicit cohort, cost/config/source fingerprints; 12 lifecycle numeric fields may vary. Guard is an explicit API for future experiment wiring, not proof of actual execution. Final targeted tests 32 passed; broader input_selection 17 passed, 1 failed on unchanged purge expectation 17 versus 16. Eight required test files passed through construction completion validator; whole-tree completion blocked by unrelated existing governed changes. Historical outputs and profit scores not rebuilt. No GPU or profit run.
Belief Update / ROI / Goal: Binding correctness is necessary before lifecycle profit calibration; 103 bound identities are not blanket formula certification. Parent profit research remains OPEN.
Open Questions: Separate FM-025/breaker/W1-reference defects, experiment wiring and source-score regeneration remain unresolved.
Next Step: Resolve or quarantine remaining audited defects, regenerate inputs and refit; wire frozen comparison guard into lifecycle replay before any ranking.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Draft design for multi-timeframe lifecycle calibration (owner chose "design first")
Decision/Output: Wrote docs/implementation_plan/lifecycle-calibration-study-design-2026-11-30.md (DRAFT) and HtmlArtifacts/lifecycle_calibration_design_20261130.html (indexed). Corrected before delivery after finding DC-FM-GPU-02 and another session's comparison ruler (CH-fm-binding-comparison-20261130, uncommitted; its 13 binding repairs and tests not rerun here): pass rules, 7 train windows and holdouts follow the card (n>=100); extension_reset_fib is fixed by the ruler and was replaced by atr_min_displacement. Round 1: 27 full replays x 5 entry points = 135 cells, CPU only. Earlier entry stages need their own execution contracts. Card's "not searching CRT thresholds now" decision appears to conflict with the objective (owner decision D6). Correction to my previous replies: the GPU-plan safeguards I could not find are in DC-FM-GPU-02, and the FM binding defects are listed on the new page; the earlier sweep (10-31, older version) already tested which numbers change trades. Estimates only; no engine run, test or measurement. No code, config or finding changed. Not committed.
Belief Update / ROI / Goal: Goal: a stable profitable lifecycle parameter region. Belief: trade count probably decides the study first; earlier-stage entries are the open route and are new hypotheses; reuse the frozen G0 rules, not new ones. Knowledge ROI: high. Action: agree D1-D6 before any run.
Open Questions: D1 base version; D2 earlier entry stages; D3 numbers; D4 confirmation data; D5 pass floor and forward test; D6 reopening the threshold-search decision.
Next Step: owner reviews the design.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30T08:48:04+05:30
Topic: FM reference repairs and unavailable input exclusions
Decision/Output: Implemented user-selected dependency 1. FM-025 declaration v3 now names the existing prior-bar ACTIVE swing book (no BOS); numeric producer unchanged. Breaker scan now starts after structural confirmation (break_pos+1), correcting FM-077/099/254; declarations revised to v3/v2/v2 and price-unit ATR/unavailable policy clarified. W1 FM-079/080/256/257 excluded from research admission with D1_REFERENCE_UNAVAILABLE; raw W1 day columns are not certified. FM-325 excluded on all stack timeframes with QUOTE_SPREAD_NOT_ADMITTED, even if populated. Exclusion reasons visible in frame/window metadata. Updated stale invalid-ATR test to the existing NaN contract; no helper arithmetic change. Final targeted regression set: 88 passed. All eight required check files passed through validate-completion after refreshing two feature-pipeline file pins with unchanged producer ASTs. Whole-tree completion BLOCKED solely by pre-existing unrelated governed changes. All 31 saved-frame admission maps checked: 102 inputs M15/H1/H4/D1, 98 W1. Historical values and scores not rebuilt. Active-model descriptive row synchronized, no activation or production parameter changes.
Belief Update / ROI / Goal: Goal remains defensible lifecycle profit calibration. This closes the listed source-reference/admission prerequisite in scope; it does not establish an economic edge or validate the remaining entire FM universe.
Open Questions: Re-enabling W1 daily references requires a separately clock-reviewed closed-D1 feed; FM-325 requires admitted same-bar quote spread. Shared-tree gate remains blocked outside this change.
Next Step: Regenerate feature inputs under corrected breaker/admission semantics and refit combinations, then use fresh actual-cohort comparison contracts.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Lifecycle calibration decisions D1-D6 accepted; decision record created
Decision/Output: Owner: "Accept all six" and asked for an artifact recording responses to prevent drift. Design doc status set to decisions accepted, not approved to run; section 11 marked accepted. New HtmlArtifacts/lifecycle_calibration_decisions_20261130.html (owner answers verbatim or marked summary, accepted decisions, locked rules, stage gates, risks, response log), indexed in the atlas and published privately at https://claude.ai/artifact/UcDf9LQyGh1DdAnp2igduB. Status page and memory updated. Rule recorded: a new owner answer goes in the response log before work changes. No code, config, run or finding. Not committed.
Belief Update / ROI / Goal: Goal: a stable profitable lifecycle parameter region. Belief: unchanged; trade count likely decides it first. Knowledge ROI: low (process). Action: start stage 0 only when asked.
Open Questions: when to start stage 0.
Next Step: owner asks for stage 0 readiness.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Lifecycle calibration stage 0 readiness (owner: "Stage 0")
Decision/Output: Report docs/analysis/lifecycle_calibration_stage0_20261130/README.md (+ grid_legality_check.py). D1 base recorded: active file SHA-256 b26a2a9b..., params hash 7de09f62... (file has the uncommitted promotion-base line). All 27 grid combinations accepted at CRTConfig/Setup/CRTEngine.from_setup construction (no bars run). Nine open FM defects: not read by the CRT state machine or stack walk; FM-025/099 feature-slot use by scored gates not traced (UNVERIFIED); proposed exclusion, no input-frame rebuild for round 1. Map B: state/reason carried, founding/age/expiry/available_at derivable, setup id missing (linked by order). One existing 3-month M15 run (no outcomes read): ~20 sweeps, 13 displacements, 9 expansions, 1.3 retests, 0.3 trades per month. Windows and corpus af115c90 (84,390 rows) confirmed; corpus clock declaration not checked; a stack_search manifest lists the reserved window as source.window (not investigated). Proposed SE-1 entry rules, B-1 matched-risk baseline; asked S0-C on other session's uncommitted ruler. Decision record republished (v2); status page and atlas updated. No code, config or finding changed. Not committed.
Belief Update / ROI / Goal: Goal: a stable profitable lifecycle parameter region. Belief: engine-booked and retest entries cannot reach the n>=100 floor; sweep, displacement and expansion entries might, before overlap. Knowledge ROI: high. Action: settle S0-A..C, then stage 1.
Open Questions: S0-A entry rules; S0-B baseline; S0-C commit of the ruler and repairs.
Next Step: owner answers S0-A..C.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30 (IST)
Topic: Stage 0 answers accepted (owner: "Accept all three")
Decision/Output: S0-A SE-1 entry rules, S0-B B-1 matched-risk baseline and S0-C accepted, with the nine-FM exclusion and no input-frame rebuild. Checked: comparison_contract.py, its test and impact manifest untracked; input_selection.py modified; HEAD still 43daee75. Decision record republished (v3), stage 0 report, status page, atlas and memory updated. No code, config, replay or finding. Not committed.
Belief Update / ROI / Goal: none
Open Questions: who commits the other session's ruler and repairs.
Next Step: commit those files, then stage 1 CPU reference.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30T10:27:29+05:30
Topic: Corrected seven-window FM input rebuild and fixed-model combination refit
Decision/Output: User requested next step after FM reference repairs. Completed EVERY_BAR barrier-reference rebuild on the current V4 seven frozen train windows via canonical study envelope, clock-admitted CandleLoader, FeaturePipeline, scale_free_frame, every_bar_rows, component cost/swap, and input_selection.combine. New aggregate run 20261130T045029Z-fmfix-combine. 89,264 raw rows; 3,154 rows had no admitted FM observation and were excluded from fitting under an outcome-independent policy frozen before the first model fit. Raw labels retained. Initial driver stopped before fitting; five completed raw runs reused after source/artifact hash verification; final driver completed all seven. 86,110 eligible rows, 102 FM columns globally, 76 tests, 7 BH survivors at q=.10; only 2 positive selected-minus-rest differences, only 1 also positive selected net mean: M15 SHORT ridge horizon16, n857, +.007208R versus rest -.166905R; selected mean positive 5/7 windows, above cell baseline 6/7 (descriptive). All 35 purge overlap checks passed; source/config/data and artifact hashes unchanged/verified. Required research-execution checks passed. Whole-tree completion BLOCKED by unrelated governed edits. No historical CRT events reused as new engine results; no reserved-holdout source spec, claim/evaluation, lifecycle grid, payout ranking or GPU execution. The corpus SSOT can read/hash full backing bytes internally before filtering; no holdout rows entered analysis. V4 warmup/corpus, exit/cost, eligibility and purge differences prevent causal FM-only before/after attribution. Outputs: fm_rebuild_report.html, JSON, all tests/survivors/eligibility/window CSVs and 26MB reproduction ZIP in workspace outputs.
Belief Update / ROI / Goal: The corrected fixed-model study supplies regenerated research inputs but no convincing profitable lifecycle region. Statistical separation from a losing control group is not sufficient; the only positive mean is tiny. Parent lifecycle calibration remains OPEN.
Open Questions: Full-engine matched reference and lifecycle frequency gate remain separate; W1 prior-day re-enablement and FM-325 source admission remain excluded.
Next Step: Replay current lifecycle baseline twice with explicit full-engine contracts, then the accepted counts-only frequency gate before threshold scoring.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-30T11:42:15+05:30
Topic: SE-1, B-1 and lifecycle-round-one quarantine implementation closure
Decision/Output: User asked to discuss and close the reviewed gaps. Consumer trace established the active M15 engine scoring gate trains on FM-025 (and proximity alias). Owner clarified: "Research context/Map B only; preserve and record frozen engine inputs (Recommended)". Recorded as S0-D in the source decisions page, now 10 accepted decisions. Added lifecycle_profiles.py: SE-1 uses canonical sweep-anchor geometry for all four earlier stages; causal full-14-TR decision ATR; 96 observed M15 bars; stop first; canonical overlap/cost/swap; counts-only output. B-1 is an explicit target-bound matched-risk all-bar benchmark with execution_equivalent=false; same-ruler comparison remains strict. Added lifecycle_round1 input profile and projected Map-B view excluding nine FMs plus dependency descendants; original engine vector untouched, trained input order/registry hash recorded. Research policy JSON pins accepted b26a2a9b base and three-parameter grid; stage-3 approval gate remains. 130 scoped synthetic tests passed; all eight required check files passed. Whole-tree completion blocked by unrelated governed edits. S0-C committed checkpoint still pending; no unrelated changes staged/committed; no stage-1 market replay, threshold scoring or GPU work. Updated source decision page and historical stage-0 note; published v3 SHA remains 9724f5b92f0e1bc2e4c3a6dd1b3787f4cd310443306266a004b9d185393f8a2b.
Belief Update / ROI / Goal: The three implementation gaps are closed without changing the frozen engine baseline or pretending B-1 is identical execution. Parent lifecycle calibration remains gated by the accepted commit prerequisite and subsequent CPU reference/frequency stages.
Open Questions: None for the clarified quarantine scope. S0-C checkpoint remains pending in the mixed working tree.
Next Step: Establish the scoped committed checkpoint before stage-1 deterministic baseline replay; do not treat these synthetic checks as market or economic validation.

---
SESSION LOG ENTRY
Date: 2026-11-30
Topic: Owner-authorized lifecycle FM registration
Decision/Output: Owner instructed "Register fm and continue no gaps". Registered FM-337 lifecycle_event_age_bars, FM-338 lifecycle_invalidation_distance_atr, FM-339 parent_child_direction_agreement with canonical features.lifecycle_math implementations and registry dispatch. Added immutable typed observation/reference identities, publication checks, explicit price-basis and ATR-definition identities, same-clock child binding and higher-timeframe parent linkage. round1_lifecycle_measurements emits JSON-safe values, unavailable reasons, reference snapshots and definition hashes. Excluded event-bound quantities from generic per-candle candidates. Existing engine vector and research quarantine unchanged; expiry remains ledger metadata. Focused suite: 177 passed. Construction checks still in progress at this entry; final evidence in workspace outputs/lifecycle_fm_completion.txt. Published v3 remains separate and unchanged.
Belief Update / Goal: The lifecycle can now measure freshness, structural distance and directional relationship without inventing new candle proxies. No profitable region or calibrated threshold is established by registration.
Open dependencies: S0-C requires a committed checkpoint before stage-1 replay. The shared working tree contains unrelated changes; no unrelated changes staged or committed. Counts and separate D6 scoring approval still follow.
Final validation: All 12 required construction check files passed. Whole-tree validator returned BLOCKED solely for undeclared governed surfaces in the pre-existing mixed working tree, not a required-check failure. Registry role coverage additionally passed with one inapplicable draft-refusal test skipped because the role catalogue is approved. Census generation and adjudication succeeded. No commit, market replay or threshold scoring was performed. User report and definition/source hashes: workspace outputs/lifecycle_fm_registration.html and lifecycle_fm_registration.json.
Next Step: Establish the S0-C scoped committed checkpoint, replay the frozen baseline twice, run counts only, then obtain the separate D6 scoring decision. Registration closes the three measurement gaps; it does not waive these gates.
---


---
📝 SESSION LOG ENTRY
Date: 2026-11-30T22:15:29+05:30
Topic: S0-C checkpoint, baseline and counts completed
Decision/Output: Isolated commit d1af23f8; native hooks 991 passed, 4 skipped. Baseline 7/7 matches across 14 independent replays. All 189 corrected grid replays verified; 85/135 cells meet n ≥ 100. Report: outputs/s0c_lifecycle_counts.html. Original edits/index and published v3 preserved.
Belief Update / ROI / Goal: Frequency supports 27 sweep, 27 displacement, 27 expansion and 4 retest cells; zero approval cells qualify. Profitability remains untested.
Open Questions: Separate D6 authority for economic scoring.
Next Step: Review the verified frequency report before deciding on stage 3.
---


---
📝 SESSION LOG ENTRY
Date: 2026-11-30T22:48:34+05:30
Topic: Frequency review before stage 3
Decision/Output: Sealed evidence unchanged. Counts admit 85 pooled cells; 64 have at least 100 long trades. Largest-window subtraction retains the floor for all 81 early-stage cells; four eligible retest cells have only 100–104 trades. Historical-rate planning supports 72 pooled cells for 100 new trades within 12 months.
Belief Update / ROI / Goal: Frequency supports further early-stage research, not profitability. The upward-move goal requires an explicit direction scope before outcomes.
Open Questions: Long-only versus pooled scoring; separate D6 authorization.
Next Step: Freeze scope and search accounting before any economic scoring; stage 3 remains unstarted.
---


---
📝 SESSION LOG ENTRY
Date: 2026-11-30T23:44:43+05:30
Topic: Stage-3 scope and search accounting freeze
Decision/Output: Frozen LC-S3-SCOPE-20261130-V1: accepted pooled-direction family of 135 cells; 85 eligible unscored and 50 frequency failures retained. SHA-256 sealed scope and ledger. BH family and declared search trial count stay 135; failed slots/neighbors retained. No additional directional family, grid refinement or extra rotation test.
Belief Update / ROI / Goal: Freeze chronology and full accounting prevent changing the search after outcomes. Frequency is not profit evidence.
Open Questions: Separate D6 scoring authorization and scoring-method/implementation preflight remain required.
Next Step: Validate and seal the scoring method before any authorized economic run. Stage 3 remains unstarted.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T00:21:55+05:30
Topic: Scoring-method validation and seal
Decision/Output: LC-S3-METHOD-V1 sealed against the unchanged 135-cell scope. 141 synthetic tests passed under a market/outcome read barrier; varying 10000-path bootstrap repeats matched exactly. Explicit canonical Account D buffer0 excludes the older mirror buffer90. DSR constants/degenerate guards, clustered inference, B-1, sizing, fees and chronology are pinned.
Belief Update / ROI / Goal: Pre-outcome component conformance is established; it is not market performance evidence or economic execution authority.
Open Questions: Separate D6 authorization and future market-driver input/integration attestation remain required.
Next Step: Review the sealed package before any authorized economic run. Stage 3 remains unstarted.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T00:44:01+05:30
Topic: Sealed scoring-package review
Decision/Output: CONFIRMED DEFECT; V1 is blocked for an economic run. Synthetic shared-boundary clocks produced five duplicate entry times and six out-of-window entries; payout rejected the sample. A disposable revalidation passed 141 tests but changed its sealed XML hash. ZIP scope-page navigation is incomplete. Original V1 bytes/source hashes remain intact; no repairs performed.
Belief Update / ROI / Goal: Component tests do not establish boundary integration or safe revalidation. Repair and reseal V2 before outcomes.
Open Questions: V2 repairs, market-driver integration and separate D6 authorization remain required.
Next Step: Address the two P1 findings in a new method version; stage 3 remains unstarted.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T01:10:07+05:30
Topic: Lifecycle scoring method V2 P1 repairs
Decision/Output: V2 sealed; both P1 findings closed by synthetic regressions. Exact V1 boundary counterexample now has zero duplicate times and zero out-of-window entries. Fresh-attempt revalidation preserves package and V1 evidence. Two attempts each passed 155 tests with identical 10,000-path toy hashes. Frozen 135/85/50 accounting unchanged.
Belief Update / ROI / Goal: Boundary-safe inference is conditional on original partial firm-day segments; no observation deletion or rerolls. Revalidation evidence belongs outside immutable seals.
Open Questions: Separate D6 authorization and market-driver population/clock/publication/B-1 integration remain pending. Stage 3 NOT STARTED.
Next Step: Review V2 and complete authorized preflight before any economic run.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T01:28:10+05:30
Topic: V2 review and authorized non-economic preflight
Decision/Output: Scoped V2 review confirms both original P1 fixes; no new P1 confirmed. Static preflight matched all 86 job pins, dependencies, reviewed clock and seven sidecars. New metadata adapter plus unchanged V2 tests passed 197 cases. V1/V2 and frozen 135/85/50 accounting preserved.
Belief Update / ROI / Goal: Source-clock identity does not prove event close/publication time or admitted-population membership. Actual producer receipt remains required; no silent label-to-close shift is permitted.
Open Questions: Actual candidate/clock/publication/B-1 producer attestation and separate D6 authorization remain missing. Economic readiness BLOCKED; stage 3 NOT STARTED.
Next Step: Produce metadata-only canonical integration receipts, resolve any clock/window conflict before outcomes, and pass the new adapter before any authorized economic run.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T02:12:34+05:30
Topic: Canonical integration receipts and V3 clock resolution
Decision/Output: Owner-authorized counts-only reconstruction preserves frozen135/85/50 accounting. Actual metadata adapter passed85eligible populations/28,526IDs;41,105clock rows,189event sources,28HTF publication frames and29,873admission/exit timestamps bound. Independent reconstruction repeats admissions byte-for-byte. Sealed exported V3 suite244passed; no economic scoring.
Belief Update / ROI / Goal: Keep label cohorts separate from physical close decisions. Include reset/expiry and verified absence in context history. Retain43nontrading boundary records as fixed bootstrap segments. V3 requires canonical re-costing for candidate/B1 on clarified clocks;237grid records change night basis, so old label-clock netR/cache reuse is forbidden.
Open Questions: Separate D6 authority and a V3-compliant economic driver remain required. No actual return/PnL values exported; stage3 NOT STARTED. Prior seals and measured source unchanged.
Next Step: Review sealed V3 metadata/binding package before any authorized economic run; do not score with stale V2 label-clock inputs.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T10:48:08+05:30
Topic: Sealed V3 non-economic review
Decision/Output: Economic clearance BLOCKED by two reproduced P1 guards: bootstrap accepts a synthetic close 15 minutes beyond the original cutoff; metadata validator accepts a stale V2 entry label in a disposable exit receipt. All 244 existing tests pass on that shadow copy. Original package and all 29,873 actual exit associations remain intact and correct.
Belief Update / ROI / Goal: Separate decision-domain bounds from source observation cutoff. Byte seals and aggregate counts cannot replace exact admission/exit/clock joins.
Open Questions: New-version repairs and regressions, verified V3 re-costing driver and separate D6 authority remain required. No economic scoring; stage 3 NOT STARTED.
Next Step: Preserve V3; repair cutoff enforcement and exit-identity/clock binding in a new immutable version before any economic run.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T11:14:31+05:30
Topic: Immutable V4 cutoff and exit-clock repairs
Decision/Output: Both V3 P1 findings repaired in sealed V4. Historical cutoff is mandatory, pinned independently of decision bounds and retained in the prepared plan. All 29,873 exits join exactly to admissions, canonical clocks and V3 producer references. Draft and exported suites each passed 274 tests; four coherent-shadow negative cases reject stale labels, duplicates, wrong bars and altered producer references.
Belief Update / ROI / Goal: Preserve fixed source history separately from simulated inherited settlements; use producer anchors plus semantic joins rather than trusting checksums or aggregate counts alone.
Open Questions: Review V4 and verify the future canonical re-costing/clock/cache driver before separate D6 economic authorization. No economic scoring; stage 3 NOT STARTED. V3, prior seals and frozen 135/85/50 accounting preserved.
Next Step: Review sealed V4 before any authorized economic run; retain the closed economic entry and prohibit stale label-clock net R/cache inputs.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-01T12:23:27+05:30
Topic: V4-bound economic driver readiness
Decision/Output: Sealed LC-S3-ECONOMIC-DRIVER-V1 supplies canonical SE-1/B1 recosting and full frozen-family orchestration. Exported 54 synthetic tests and metadata preflight pass: 189 source caches, 29,873 exit joins, 28,526 eligible B1 bindings. Missing D6 and inactive-template probes reject before loaders; no actual outcomes or economic scoring. V4/V3 preserved.
Belief Update / ROI / Goal: Technical integration readiness is distinct from economic authorization. Rebuild both candidate and B1 net R from canonical gross R and joined physical clocks; never reuse label-clock net caches.
Open Questions: Only later explicit owner D6 authorization remains for an actual run; runtime and economic results remain unmeasured. Stage 3 NOT_STARTED; production authority absent. Global shared-tree completion remains separately blocked by unrelated changes.
Next Step: Supply a later D6 owner record bound to driver seal 27bfc448a742c34e9fd69f8270cc5eebe3e0c5fbcb99adceea29259a7eb8370d, reviewed V4, scope and checkpoint before any economic run.
---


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
Date: 2026-12-20T13:30:00+05:30
Topic: Findings F-142..F-148 commit check; F-148 Evidence path and stale definition pages
Decision/Output: F-142..F-148 and their evidence were already tracked at 9b297c32; tests/test_current_findings.py 11/11 pass. Owner-approved fixes: F-148 Evidence now cites `docs/analysis/live_leads_f148_20261129/README.md` (a file, not a directory) so test_epistemic_invariants [Likely] passes; rebuilt HtmlArtifacts/fm_id_values.html and fm_schema_names_aliases_formulas.html via build_definition_pages.py --write after the market_ontology.yaml change. No finding conclusion changed (DOC_DRIFT auto-fix).
Belief Update / ROI / Goal: none (pure mechanics).
Open Questions: Pre-existing failures remain: F-064 Certain evidence has no file path; archive MANIFEST sha256 mismatches (likely CRLF vs LF checkout); claude-operating-details.md links to missing docs/analysis/README.md; test_config_promotion_fixes ModuleNotFoundError config_layer in a Linux checkout (UNVERIFIED on owner's Windows venv).
Next Step: Owner decides whether to address the pre-existing governance failures.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-20T14:45:00+05:30
Topic: Lookahead check for swing/BOS, volatility_regime and session split (indicator-layer review follow-up)
Decision/Output: The three leaks reported by the cross-repo indicator review exist on `main` (35-feature schema: centred swing window, full-frame ATR rank, `<8/<16` session partition) but are already closed on `semanticos_impl`: FC1-A publishes swings shifted by k (`swing_high_causal_confirmed`), FC1-D binds `volatility_regime` to the rolling-200 causal rank, and FM-052 v4.0 moved sessions to `session_windows_utc` via `session_classifier`, which keeps feature windows and CRT filter bands (00-03/07-10/13-16) separate by design. Measured on XAUUSD M15 week 2026-10-12 (460 bars): all 79 canonical features prefix-invariant on semanticos_impl; on main 6 of 35 change when future bars are appended (swing_low, sweep_detected, liquidity_sweep, lower_low, break_of_structure, higher_high). Added tests/test_feature_pipeline_prefix_invariance.py (whole-vector guard); mutation check: binding volatility_regime to the global rank fails it, binding swing_high to the centred pivot trips finalize.
Open Questions: Whether models/baselines trained from `main`-era features are still in use anywhere; none retrained, no promotion.
Next Step: Owner reviews the PR; decide whether `main` should take semanticos_impl's feature layer.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-20T15:10:00+05:30
Topic: CI installs pytest for governance green-floor and ERP harness (owner-requested, separate from PR #2)
Decision/Output: governance.yml now installs pytest pandas pyyaml numpy jsonschema; erp-test-harness.yml adds pytest. Local run on Python 3.10 with exactly those deps: harness subset 199 passed / 3 skipped; governance floor runs (previously never started) and reports 13 failed / 983 passed / 15 skipped. Failures are pre-existing, not caused by the workflow change: session log 47 entries > cap 30, decision_chain producer source drift (200 items), stale geometry census (F-148 live_scan.py), F-083 measurement-contract hash mismatches, corpus read lint, plus checkout-only gaps (gitignored models/ and data/mt5 artifacts, a Windows-path test on Linux).
Belief Update / ROI / Goal: Goal: make CI enforce something. Belief: the E-001 green floor has never actually run in CI (pytest absent), so the "curated green" set has drifted red unobserved. Action: owner decides which reds to fix or move out of GREEN_FLOOR.
Open Questions: Whether to rotate the session log and regenerate census/registry artifacts as separate changes.
Next Step: Owner reviews PR; triage the 13 floor failures.
---
