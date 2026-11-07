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
Date: 2026-11-07 01:10 IST
Topic: EPIC-87 carry commit: logs rotated, 2 of 4 floor reds fixed, 2 remain (not mine)
Decision/Output: User chose "Rotate log first". Rotated assistant_project.md and llm_project_assistant.md to the newest 20 entries with scripts/maintenance/rotate_session_log.py (working copy: 40 + 20 entries archived verbatim to docs/analysis/session-log-archive/session-log-2026-11-04_to_2026-11-06.md and docs/analysis/llm_project_assistant-archive/llm_project_assistant-2026-06-15_to_2026-11-04.md; the commit tree carries the same rotation of HEAD + my 9 entries, nothing lost, none duplicated). Re-ran the pre-commit floor: 3 failed / 969 passed (was 4 / 968). Fixed: (a) log cap, now 20 each; (b) test_doc_citations, which was MINE: my +17 TradeJournal lines moved _write_trades/_write_summary/_write_events, so entry-exit-map.md citations 2486/2463/2509 became 2503/2480/2526 (CLAUDE.md 6.3), edited in the working copy and in the commit tree. Remaining: (c) test_findings_evidence_paths_resolve fails only under the temp index, because F-103 (another session's uncommitted edit) cites tests/test_strategy_order_boundary.py, which that session staged in the real index but my temp index lacks; passes under the real index; (d) test_decision_chain_source_and_alias_floor, 176 problems at an exported HEAD snapshot (179 in the working copy), pre-existing, decision-chain registry stale. HEAD still 3979ffea, nothing committed. Exported tree checked: 59 tests pass (citations, both log caps, overnight swap, cost reconciliation).
Belief Update / ROI / Goal: Goal: land the measured-carry basis in git without touching other sessions' work. Belief: the floor cannot go green for this commit from my side, since (c) and (d) are outside my hunks; a pre-existing red (d) means any commit that triggers the hook fails today. Knowledge ROI: medium. Action: user decides whether to bypass the hook for (c)+(d).
Open Questions: bypass the hook with --no-verify (precedent 9add0e34)? M15 limit?
Next Step: user answer.
---
📝 SESSION LOG ENTRY
Date: 2026-11-07 00:10 IST
Topic: EPIC-87 carry change committed (user: "Commit carry change"), own hunks only
Decision/Output: Committed the EPIC-87 overnight-carry work through a temp index so no other session's file or hunk went in. Included: FundedNext XAUUSD swap keys in the three v2_htfcrt configs, ComponentCostModel swap/triple-day support in src/research/costs.py, my TradeJournal hunks of src/runtime/backtest_v2.py (first 7 of 22 zero-context hunks, lines 1693-1837; the rest, from line 2880 on, belong to another session), tests/test_overnight_swap.py (new, 28 tests), tests/test_cost_reconciliation.py, execution_state_equation.md CR-04, amendment 1 prereg, the EPIC-87 tracker, STORY-87.8 lifecycle notes, and only the 8 EPIC-87 entries (+8 cross-links) of the two session logs. Left uncommitted on purpose: src/core/position_sizing.py and src/research/passive_benchmark.py (an unfamiliar account_change_pct move, another session's WIP) and all other-session log entries. Checks: 47 tests pass (test_overnight_swap + test_cost_reconciliation); the committed backtest_v2 blob compiles.
Belief Update / ROI / Goal: Goal: keep the measured-carry basis on the record before more EPIC-87 batches. Belief: the carry basis is now recoverable from git, not only the working copy. Knowledge ROI: medium (removes the risk that a concurrent session overwrites it). Action: user decides the M15 limit; the committed contract is unchanged.
Open Questions: M15 20,000-bar limit (raise or chunk)? expected-trade check before holdout shots (prereg amendment)?
Next Step: user answer.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 22:30 IST
Topic: EPIC-87 D1 batch finished (34 cells, carry measured); advance rule applied, no cell advances
Decision/Output: 34 D1 cells, carry measured, train window 2024-05-21..2026-07-03, all COMPLETED (batch 21:40-22:16). Advance rule: NO cell advances, because none reached 30 train trades (max 19, S12 LONG); 19 cells booked 0 trades, 15 booked 1-29. The 7 cells with a positive mean are all LONG with tiny n: S12 +0.405 (n19), S8 +0.571 (n13), S15 +0.553 (n12), S11 +0.319 (n16), S9 +0.448 (n8), S14 +1.832 (n3), S13 +0.224 (n2); all SHORT cells that traded are negative (n 1 to 4). Not evidence: below the floor and best-of-34 selection. Gold drift again (long-only). No D1 holdout is eligible, so none is spent. A D1 holdout (66 bars) could not reach 30 trades anyway. Execution ids in scratchpad batch_d1_progress.jsonl. No failed cell, no strategy errors. Nothing committed.
Belief Update / ROI / Goal: Goal: which strategy works on which timeframe under Account C. Belief: D1 is not measurable with this corpus, 2 years of D1 is about 500 bars and the strategies trade too rarely (max 19 trades) to meet the pre-registered 30-trade floor; the three timeframes agree that the only positives are long-only (gold drift) and none beats passive drift or the 95th random-entry percentile. Knowledge ROI: medium (closes D1 cheaply; the study so far finds no strategy/timeframe with an edge beyond drift). Action: user decides M15 (needs the 20,000-bar limit lifted or chunking, the only remaining timeframe with enough trades), commit of the carry change, and whether a results page/summary of the whole EPIC is wanted.
Open Questions: M15 limit? commit carry change? write the cross-timeframe summary (finding) once M15 is in?
Next Step: user answer.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 21:45 IST
Topic: EPIC-87 five H4 holdout shots spent (user: "Spend 5 H4 shots"); all INSUFFICIENT_TRADES
Decision/Output: H4 holdout (window by M15 children 2026-07-05 21:00 to 2026-10-06 09:00 H4 labels, 400 bars), one shot each, all COMPLETED, 0 PASS, all 5 INSUFFICIENT_TRADES (n<30) as forecast: S3 LONG n=2, mean net R +0.661 (train +0.385), random-entry pct 67; S15 LONG n=9, mean net R +0.625 (train +0.373), random-entry pct 91; S9 LONG n=14, mean net R -0.028 (train +0.216), random-entry pct 49; S12 LONG n=14, mean net R +0.034 (train +0.205), random-entry pct 63; S8 LONG n=7, mean net R -0.212 (train +0.154), random-entry pct 38. Point estimates (not tests, n of 2 to 14): S3 +0.661 (n2) and S15 +0.625 (n9) positive, S12 +0.034 (n14) flat, S9 -0.028 (n14) and S8 -0.212 (n7) negative; no CI was computed by the route (below the trade floor), so none of these is evidence either way. 5 more trial keys spent (10 of 10 holdout keys used this study). economic_claims_allowed false. Batch 21:30-21:35, execution ids in scratchpad holdout_h4_progress.jsonl; 10 claim files now in results/research_execution/holdout_claims. Nothing committed.
Belief Update / ROI / Goal: Goal: which strategy works on which timeframe under Account C. Belief: as forecast, the H4 holdout cannot decide anything under the 30-trade rule; the shots spent keys without producing a verdict, so H4 for these 5 strategies is now closed to this study with an unresolved answer. The two positive point estimates (n=2, n=9) are noise-sized. Knowledge ROI: low-medium (confirms the power limit; a pre-registered K=5 on H4 was never able to PASS). Action: user decides D1 batch (even fewer bars, same power problem), M15 limit, commit of the carry change; any future timeframe holdout should check expected trades against the floor BEFORE the shot.
Open Questions: D1 batch? commit carry change? M15 limit or chunk? should the prereg get an amendment requiring an expected-trade check before a holdout shot?
Next Step: user answer.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 21:25 IST
Topic: EPIC-87 H4 batch finished (34 cells, carry measured); advance rule applied
Decision/Output: 34 H4 cells, carry measured, train window 2024-05-21..2026-07-03, all COMPLETED (batch 20:05-21:13). Advance rule (>=30 train trades, mean net R > 0, top 5): 8 qualify, 5 advance: S3 LONG +0.385R n=32 (random-entry pct 34); S15 LONG +0.373R n=74 (random-entry pct 79); S9 LONG +0.216R n=142 (random-entry pct 59); S12 LONG +0.205R n=147 (random-entry pct 54); S8 LONG +0.154R n=152 (random-entry pct 39). 10 cells booked 0 trades (S2, S4, S5, S6, S7 both sides), 11 booked 1-29 trades. No cell reaches the >95th random-entry percentile (max 79, S15 LONG). Only S15, S9, S12 LONG beat the every-bar same-side mean; S3 LONG (+0.385 vs +0.436) and S8 LONG (+0.154 vs +0.193) do not. All 5 trail the same-entry passive drift (S3 +0.644, S15 +0.496, S9 +0.292, S12 +0.304, S8 +0.357). Same picture as H1: LONG-only positives (gold drift); every SHORT cell with 30+ trades except S12 SHORT +0.008 is negative. POWER WARNING: an H4 holdout has 400 bars, about 13% of the train bars, so expected holdout trades are roughly 4 (S3), 10 (S15), 18 (S9), 19 (S12), 20 (S8), all below the 30-trade minimum: a holdout shot on these cannot PASS and would only spend the key. S3/S15/S12 LONG H1 holdouts were already spent and failed (different trial keys). Best of 34, so ranks are optimistic. Not a claim; no holdout spent. Execution ids in scratchpad batch_h4_progress.jsonl. No failed cell, no strategy errors. Nothing committed.
Belief Update / ROI / Goal: Goal: which strategy works on which timeframe under Account C. Belief: H4 repeats H1: long-side positives that trail passive drift and sit at 34th-79th random-entry percentile; and an H4 holdout is structurally underpowered (400 bars), so the sealed verdict rule would return INSUFFICIENT_TRADES for most advancing cells. Knowledge ROI: medium-high (second timeframe agrees; exposes a power limit in the holdout design). Action: user decides holdout spend (recommend not for the underpowered ones), D1 batch, M15 limit, commit carry change.
Open Questions: spend H4 holdouts anyway? D1 batch (even fewer bars, likely all under 30 trades)? commit carry change? M15 limit?
Next Step: user answer.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 20:15 IST
Topic: EPIC-87 five H1 holdout shots spent (user: "Spend 5 shots"); all negative
Decision/Output: Holdout (2026-07-05 22:00 to 2026-10-06 15:00 UTC, 1,534 H1 bars), one shot each, all COMPLETED, 0 PASS. S3 LONG: n=22, mean net R -0.225 (train +0.325), INSUFFICIENT_TRADES, random-entry pct 21; S15 LONG: n=26, mean net R -0.013 (train +0.173), INSUFFICIENT_TRADES, random-entry pct 51; S13 LONG: n=6, mean net R -0.529 (train +0.172), INSUFFICIENT_TRADES, random-entry pct 21; S12 LONG: n=53, mean net R -0.303 (train +0.128), FAIL, random-entry pct 12; S1 LONG: n=19, mean net R -0.102 (train +0.123), INSUFFICIENT_TRADES, random-entry pct 42. All five holdout means are negative; every train sign flipped. 4 are INSUFFICIENT_TRADES (n<30: 22, 26, 6, 19) and only S12 LONG (n=53) reached the bootstrap: FAIL, CI [-0.638, +0.038]. Reading: the H1 train positives were gold drift and selection (best of 34); nothing survives out of sample. Rung-1 information only (window already touched by earlier studies); economic_claims_allowed false. 5 of 5 shots spent. Method: holdout plans prepared on corpus@2026-07-05..2026-10-06 (H1 projection), one-shot claim written exactly as launch_execution does (no job record); batch 20:00-20:04; execution ids in scratchpad holdout_progress.jsonl. The verdicts are the route's own pre-registered rule (>=30 trades and 95% bootstrap lower bound > 0). Nothing committed.
Belief Update / ROI / Goal: Goal: which strategy works on which timeframe under Account C. Belief: no H1 strategy shows an edge beyond gold drift; train positives did not survive (sign flip 5/5), consistent with the controls on train (no cell >95th pct, all trailing passive drift). Knowledge ROI: high (H1 closed for these 5; 29 H1 cells never advanced). Action: user chooses next: H4/D1 batches, M15 limit decision, commit carry change.
Open Questions: commit the carry change? raise M15 limit or chunk? run H4 and D1 batches (34 cells each)? diagnose S6/S7 zero-signal cells?
Next Step: user answer; H4 batch is the cheapest next (fewer bars, so faster) but trade counts will be lower.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 19:25 IST
Topic: EPIC-87 H1 batch finished (34 cells, carry measured); advance rule applied
Decision/Output: 34 H1 cells, carry measured, all COMPLETED. Advance rule (>=30 train trades, mean net R > 0, top 5 by mean net R): 13 cells qualify, 5 advance: S3 LONG +0.325R n=129 (random-entry pct 59); S15 LONG +0.173R n=214 (random-entry pct 72); S13 LONG +0.172R n=75 (random-entry pct 57); S12 LONG +0.128R n=458 (random-entry pct 58); S1 LONG +0.123R n=130 (random-entry pct 52). 9 cells booked 0 trades (S2 both, S4 LONG, S5 both, S6 both, S7 both), 1 booked <30 (S4 SHORT n=2). No cell reaches the >95th random-entry percentile the PASS reading needs (max 78, S15 SHORT). All 5 advancing cells beat the every-bar same-side mean but all 5 sit BELOW the same-entry passive drift (e.g. S3 +0.325 vs +0.493). Of the 13 SHORT cells that traded, 11 are negative (positives: S15 SHORT +0.037, S13 SHORT +0.010); the positives are LONG-concentrated, consistent with gold drift. Selection: best of 34, so the top-5 ranks are optimistic. Not a claim; no holdout spent. Batch ran 17:40-19:14, about 2.6 min per cell, no failed cell, no strategy errors. Refusals: account-gate next_trade_loss_limit on S8, S9, S11, S12, S14, S15 cells, net_target_below_min dominant on S5 (835/1252). S6/S7 show no trades and no refusals (not diagnosed here). Nothing committed; no holdout spent; M15 limit decision still open.
Belief Update / ROI / Goal: Goal: find which strategy works on which timeframe under Account C. Belief: on H1 the only positive net-of-carry cells are long-side and all trail the passive long drift, so no evidence of strategy skill beyond gold's drift; 5 cells qualify for a holdout shot by rule, not by merit. Knowledge ROI: high (34-cell map, includes 9 dead cells). Action: user decides holdout spend for the 5, M15 limit, commit of carry change.
Open Questions: spend 5 holdout shots now? commit carry change? raise M15 limit? diagnose S6/S7 zero-signal cells (F-116 area)?
Next Step: user answer on the three decisions; then H4/D1 batches.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 17:45 IST
Topic: EPIC-87 overnight carry measured from FundedNext (XAUUSD swap + Wednesday triple); amendment 1; H1 batch restarted
Decision/Output: User order "Measure as per funded next" (after INCOMPLETE_CARRY_COSTS on the first runs). FundedNext MCP read 2026-11-06: get_swap_points XAUUSD buy -107.151 / sell -46.917; swap_calculator (MT5, 1 lot) Mon->Tue, Tue->Wed, Thu->Fri -107.151 (buy), Wed->Thu -321.453 (3x), Fri->Mon -107.151 (1x), sell -46.917 / -140.751 (Wed->Thu); help article: triple swap on Wednesday for forex and metals. 1 lot = 100 oz (contract_size) so -1.07151 / -0.46917 USD/oz/night. Changes: configs/production/v2_htfcrt_2026_08.json (active, per the user order) and the btcusd and e01lifecycle shadow clones: round_trip_cost gains swap_long_per_night, swap_short_per_night, swap_triple_weekday 2, swap_triple_multiplier 3.0 (hash match YES on all three); src/research/costs.py: ComponentCostModel fields swap_triple_weekday/swap_triple_multiplier, swap_night_weight(), from_spec_block reads SWAP_BLOCK_KEYS all-or-nothing via _swap_from_block; src/runtime/backtest_v2.py: TradeJournal._rollover_weekdays, _rollovers_crossed (honest count), _swap_nights (weighted), on_trade_closed charges the weighted nights. Tests: new tests/test_overnight_swap.py (28), tests/test_cost_reconciliation.py adjusted (the unmeasured case now builds a no-swap block). Planted breaks: 9 in costs.py + 8 in the journal, all caught. Existing reds checked and NOT mine: tests/test_mt5_demo.py + tests/research/test_gpu_exit_parity_current.py = 25 fail identically with the swap switched off in memory; test_shadow_registry_differs_from_its_base_only_in_router_and_notes and test_doc_citations fail at HEAD too (base vs shadow differ in 10 sections at HEAD; a citation off by more than 30 lines before my edit). Docs: execution_state_equation.md section 13 CR-04 updated; amendment file docs/research/preregistration-epic87-amendment-1-carry.md (sealed prereg and contract untouched; they carry the prereg hash). Old H1 batch stopped after 4 cells (S1 SHORT, S2 LONG/SHORT, S3 LONG under unmeasured carry: SUPERSEDED) and all 34 H1 cells restarted. First cell S1 LONG H1 full train window (execution_id 2124d84a770ce9c69e94f70c508b1b081d70af4651f428328643a9103abede10, report sha256 7b136aa9...): status COMPLETED, the SAME 130 trades, 50 held overnight now carry_status CHARGED (nights_held 1: 44, 2: 5, 3: 1), 80 same-session unchanged; mean net R +0.123 (was +0.171; mean carry -0.048R, worst single trade -0.37R), PF 1.19, 52nd percentile of the random-entry means (was 56). Limits: today's swap applied to all history; rollover time is the calendar's; controls stay carry-free close-to-close; TP1-partial weighting not exercised. Not committed. Rule learned: while a batch runs do not edit src/ or configs/ (the route hashes them).
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: carry shaves about 0.05R off an H1 gold cell that holds overnight in 38% of trades, enough to matter against edges of this size, and the status now reads COMPLETED so a later PASS is no longer provisional on carry (still provisional on the swap-history assumption). Knowledge ROI: high (a named gap closed with the broker's own numbers). Action: let the 34-cell batch finish, then rank cells by train mean net R.
Open Questions: commit this change (config, src, tests, amendment)? whether to read historical swap rates from the MT5 terminal later.
Next Step: batch finishes (about 90 min), then summarize all H1 cells against the advance rule and controls.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 17:10 IST
Topic: EPIC-87 timed one full-train-window cell: S1 LONG H1 (about 2.6 min); M15 blocked by the 20,000-bar limit
Decision/Output: User said "Time one cell first". Prepared and ran S1 LONG H1 over the full train window 2024-05-21..2026-07-03 (execution_id 245a32bb46aa88d34e9fd292d4c44f079cb5ff5418143b6479aeee6344a7e775, FM-095 focus, account C, projection from the joined M15 corpus): plan preparation 28 s (hashing every src/configs/models file) + worker 128 s. Result (train data, exploration, not a claim): 12,451 evaluated H1 bars, 187 directional signals (12,096 bars SCORE_BELOW_MINIMUM), 45 overlap-suppressed, 12 refused by net_target_below_min, 2 SIZING_REJECTED, 130 trades, 52 wins (40%), mean net R +0.171, profit factor 1.28, sum 22.2R. Daily-cap and exposure gates never bound. Status INCOMPLETE_CARRY_COSTS (carry unmeasured). Controls COMPLETED: strategy at the 56th percentile of the 100 random-entry means (p05 -0.35, p95 +0.62, mean +0.14) so it does not clear the sealed >95 reading; every-bar same-side mean +0.105 (strategy higher); passive drift over the same entries +0.322, so net minus passive is -0.152 (gold rose over the window; this is the drift the controls exist for). It meets the advance rule (>= 30 trades, mean > 0) but advancement is ranked across all cells and is not a claim. Time estimate for all 136 cells (extrapolation, M15 UNVERIFIED): H1 34 cells about 90 min; H4 and D1 are smaller frames (likely 1-2 min each); M15 cells cannot run: policy exploration.max_evaluation_bars is 20000 and the M15 train window is 50,077 bars, so the worker refuses (no silent truncation). Needs a user decision: raise the limit in configs/research/hypothesis_research_policy.json (a configs change, so every plan prepared before it is refused and the contract's frozen identity is unaffected because the policy is not a contract field) or chunk the M15 window. D: has 3.0 GB free; each run writes about 1.5 MB (report.json sha256 9eff5a41..., evidence.jsonl ee5325a6...). No holdout touched.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: H1 cells are cheap enough to run sequentially; the first full-window cell shows positive net R that the controls attribute mostly to gold's drift (56th percentile, passive same-entry +0.32), exactly the trap the controls were built for. Knowledge ROI: high (cost known; M15 blocker found before queuing). Action: decide the M15 limit, then run the H1 cells.
Open Questions: raise exploration.max_evaluation_bars for M15 or chunk? run the 34 H1 cells now?
Next Step: user decision on the M15 limit and go-ahead for the H1 batch.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 16:40 IST
Topic: EPIC-87 first exploration slice after the seal: S1 LONG H1, one month (pipeline check, 5 trades)
Decision/Output: User picked "S1 LONG H1, 1 month". Prepared the plan after the sealing commit (3979ffea) so the route's source hashes include the contract: execution_id d05a8657f05a52ade06bb3a1ade35c6ef9d8907d3627fe47cc2383b7c58412dc, account_backtest, corpus:data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv@2026-06-03..2026-07-03 projected to H1 (ParentCandleBuilder, fx_metals), FM-095 (first selectable S1 focus; FM is an observation focus, same trial), config v2_htfcrt_2026_08 / Account C. Plan written like launch_execution does and the worker run as the registry command does (python -m src.research.strategy_execution); no job-manager record was created. Result (train data, not a claim): 518 evaluated H1 bars, 500 SCORE_BELOW_MINIMUM, 8 directional signals, 1 overlap-suppressed, 2 refused by net_target_below_min (Account C minimum net target: e.g. net 5,806 vs min 7,560 INR), 5 trades: 1 TP2 win (+1.98R) and 4 stops (about -1.0R each), mean net R -0.408, profit factor 0.49. Daily-cap and exposure gates never bound (every admission daily_loss_pct 0.0, potential 1.5). Status INCOMPLETE_CARRY_COSTS: 3 trades were held across a market close and overnight carry is unmeasured, so any later PASS on such a cell is provisional. Controls COMPLETED: strategy mean net R -0.408 sits at the 47th percentile of the 100 random-entry means (p05 -1.61, p95 +1.50, mean -0.24); every-bar same-side mean R -0.103 at 6-bar holding and 0.76% stop share. n=5 is far below the 30-trade floor, so the advance rule is not evaluated here; it is judged per cell on the full train window. Passive benchmark FM-153 UNAVAILABLE: allocation below the minimum lot. Evidence file has 5 trade + 2 refusal + 1 controls rows; bar-time record and account_admission present on every row. Artifacts under results/research_execution/d05a8657f05a52ade06bb3a1ade35c6ef9d8907d3627fe47cc2383b7c58412dc (gitignored): report.json sha256 2ace9d8682cc23b3390e..., evidence.jsonl 549691916068e9b55644..., request.json a3f36dea751984f90a16.... No holdout touched; contract trust status unchanged (mt00/mt01 UNRUN).
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: the sealed route runs end to end on a projected timeframe and writes complete evidence; on this single month S1 LONG H1 trades too rarely to say anything (8 signals, SCORE_BELOW_MINIMUM on 96% of bars), and the Account C minimum-net-target rule, not the daily cap, is the constraint that bound. Knowledge ROI: medium (pipeline proven; the first look at which constraint binds). Action: widen to the full train window per cell before judging any cell; trade counts per cell decide how many cells can ever reach 30.
Open Questions: run order for the 136 cells (full train window each takes how long on H1 vs M15); whether to record job-manager entries for runs started from the CLI; the passive benchmark is unavailable on Account C at gold prices.
Next Step: user choice of the next slice or "run all H1 cells on the full train window".
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 16:19 IST
Topic: EPIC-87 pre-registration SEALED (MC-TFRAME-ACCTC-XAUUSD-V1); accidental git stash restored
Decision/Output: On the user's order ("Yes, seal") I sealed the pre-registration: new contract configs/research/measurement_contracts/instances/MC-TFRAME-ACCTC-XAUUSD-V1.json (schema 1.0.0, validates; the 3 VCRT instances and the family-registry binding test fail for pre-existing reasons not touched here). It freezes code d264ea54, corpus sha256 878c8942, the pre-registration sha256 32a499f53edc6c4abcc6ebbcf8c375eafe1326b2710cf45ba1e3ea957ca9b424 over the committed LF bytes, 136 cells (17 strategies x 2 directions x 4 timeframes), train/holdout windows, Account C limits with the look-ahead, advance rule (>= 30 train trades, mean net R > 0, <= 5 cells), holdout rule (route: >= 30 trades and 95% bootstrap lower bound > 0) plus the accepted controls rule, multiplicity hierarchical_stage_gate, mt00/mt01 UNRUN, economic_claims_allowed false. Pre-registration header and section 11 record the seal; B5 closed. Queue: 87.7, 87.11, 87.3 done; 87.8 unblocked. MISTAKE (disclosed): while investigating a test failure I ran 'git stash -q' by accident on the shared working copy; it set aside every session's tracked edits for about a minute. I ran 'git stash pop' at once: it applied cleanly, the three older stashes are untouched, my sealed prereg hash re-verified (LF-normalized sha equal), and the log entries and index state are back. Any other session that wrote to a tracked file in that minute should be checked. Important for the next step: the research route hashes every src/ and configs/ file, so plans must be prepared AFTER the sealing commit. No exploration run, no holdout claim, no result read.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: the plan is now frozen and auditable (contract + hash + code commit); a one-word exploratory command on a shared checkout can silently disturb other sessions, so read-only checks must be read-only. Knowledge ROI: medium (unblocks 87.8). Action: commit the seal, then prepare plans and run train-window slices.
Open Questions: which train slice to start with (a cell and a short window); whether to commit the tracker file.
Next Step: commit; prepare the first plan after the sealing commit; exploration slices (87.8).
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 16:05 IST
Topic: EPIC-87 answers recorded (controls gating accepted, MT5 data constraint confirmed) and commit approved; tracker artifact published
Decision/Output: User answered: (1) yes - a holdout PASS counts as rung-1 information only if the cell's percentile among the 100 random-entry means is > 95 AND its mean net R exceeds the every-bar same-side mean (pre-registration section 7; blocker B1 closed). (2) "x months means mt5 terminal will share values of coins data for x months": the terminal serves a limited number of past months per instrument, so that history is the hard limit; x is not stated and stays UNKNOWN (measured: XAUUSD M5 ~9 months, joined M15 ~29 months); nothing fetched or extrapolated; section 10 CONFIRMED. (3) commit approved with the hook skipped. Also published the EPIC-87 Audit Tracker artifact (source HtmlArtifacts/epic87_tracker.html; slug b2864f94-da86-4c13-9e79-6020abb1456f) and CORRECTED counts I had overstated: controls tests 11 not 12; planted breaks exclude no-op control rows (controls 11, evidence 8, gate 9). Not sealed: contract id and frozen hash (B5) and the user's go-ahead remain. No measurement run, no holdout spent.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: all four pre-registration blockers except B5 are closed; the data bound is the terminal's history, not a number we know. Knowledge ROI: medium (unblocks sealing). Action: commit, then B5 and seal on the user's go-ahead.
Open Questions: seal now (assign MC id and freeze hash)? the value of x.
Next Step: commit; seal on approval; then exploration slices (87.8).
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 15:00 IST
Topic: EPIC-87 decisions applied — next-trade-loss look-ahead (87.5), matched controls (87.11), advance rule and M5 recorded
Decision/Output: User answered the sealing questions: advance rule accepted with up to 5 cells ("Almost 5 cells acceptable"), gate should look at the next trade's possible loss, M5/data bounded by what the MT5 terminal shared, "Build". (1) strategy_execution.account_gate gains a study-only look-ahead (make_journal(..., next_trade_loss_lookahead=True), passed only by execute_request): refuse when booked same-UTC-day loss + trade_risk_pct (1.5% budget) > max_daily_loss_pct, reason next_trade_loss_limit; Account C now admits at most 3 stops/day (4.14%). UltronRiskGate, paper/equation callers and active config untouched; each attempt stores potential_loss_pct; risk summary counts the new reason. (2) src/research/route_controls.py (STORY-87.11) reuses Program 12 timeframe_ladder.controls: random-entry 100 seeds 20261005+i + every-bar same-side, passive close-to-close R, confined to the evaluated window; report['controls'] plus a controls row in evidence.jsonl and the risk summary; NO_TRADES/UNAVAILABLE named, never zero. (3) Measured: XAUUSD M5 file = 2025-10-06..2026-07-02 (52,198 rows), ends before the holdout and has no clock_id, so M5 stays out; my reading of "sharing past x months" is UNVERIFIED and recorded as such (pre-registration section 10). Tests: +3 look-ahead, +11 controls, evidence/projection tests adjusted; related set 101+ passed. Planted breaks (no-op control rows not counted; CORRECTED: an earlier draft of this line counted them and said 12 control tests): gate 9 (8 caught by the unit tests, the worker flag caught by the projection test after the first source-inspection test proved blind), controls 11 (p95 survivor fixed with a band test), evidence 8 (all caught across the two files). Docs: pre-registration sections 5-10, implementation doc 2.4/2.7/tables, queue 87.11 in_progress, 87.5 done. Nothing committed, nothing sealed, no measurement run, no holdout spent.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: a single-line source-inspection test is invisible to in-memory mutation, so a wiring flag needs a behavioural assertion; the look-ahead budget (1.5%) bounds stops except across gaps. Knowledge ROI: medium-high (closes B1/B2/B4, narrows B3). Action: user reviews the controls-gating proposal, then seal and run exploration slices.
Open Questions: does "sharing past x months" mean what section 10 says; how controls gate a PASS (percentile > 95 and beat every-bar); commit approval and hook skip.
Next Step: user review of section 7 proposal, then B5 (contract id, frozen hash) and sealing.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 14:40 IST
Topic: EPIC-87 build to the sealing gate — Account C caps (87.5), timeframe projections (87.2), evidence rows + risk summary (87.6/87.9), pre-registration draft (87.7); user ended parallel sessions
Decision/Output: (1) 87.5: strategy_execution.account_gate refuses a trade when booked same-UTC-day pre-tax losses >= max_daily_loss_pct (UltronRiskGate check 4 semantics) or open risk + trade risk > max_portfolio_risk_pct (check 5); limits read through AccountRules.gate_limit; every attempt stores {daily_loss_pct, open_risk_pct, gate}. MEASURED: a full Account C stop = 1.38% of capital pre-tax, so after 3 stops (4.14% < 4.5%) the gate admits a 4th and the day ends at 5.52% (> FundedNext 5%, which no code enforces); the config comment's '3 full losses' assumes otherwise. Not changed (UltronRiskGate's own semantics); counted as days_booked_over_cap; decision left to the user. (2) 87.2: first design stored HTF files; registry refused them (FORENSIC, CORPUS_AUTHORITY section 3), 4 clock records reverted, files archived under results/epic87/timeframe_build_rejected_2026-11-06. Now src/research/timeframe_build.py projects in memory with ParentCandleBuilder direct from M15 on the fx_metals calendar, leading+trailing bucket dropped; parity vs MT5 native H4 3093/3093, H1 11826/11826. Window membership by M15 children (label membership dropped the 4h Sunday stub and the whole 6 Jul D1 bar): holdout bars M15 6138 / H1 1534 / H4 400 / D1 66. Route accepts a timeframe; plan records the projection; worker refuses a changed parent. (3) 87.6/87.9: src/research/route_evidence.py writes evidence.jsonl beside each report (null+named never zero) and risk_summary() (information only). (4) docs/research/preregistration-epic87-timeframe-account-c.md DRAFT, unsealed; blockers B1 controls (new STORY-87.11), B2 advance rule/K, B3 M5 clock, B4 overshoot decision. Tests: +5 account limits, +8 timeframe build, +8 route projection, +8 evidence; related set 137 passed / 1 known stale (paper daily limit). Planted breaks: 5+6+3+2+7+12 caught; 3 survivors found and fixed (worker label window, flat trade as loss, evidence hook for scanner). Docs: implementation doc sections 2.4-2.6, design doc 7.7; queue 87.5 done, 87.2/87.6/87.7/87.9/87.10 in_progress, 87.11 added. Nothing committed; no measurement run; no holdout spent.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: the gate lets Account C's day overshoot the prop firm's 5% by one full stop (information that changes how the results must be read); label-based window membership silently loses the first trading day of any projected holdout. Knowledge ROI: high (both were invisible until measured on real bars). Action: user decisions B2-B4, then controls (87.11), then seal.
Open Questions: advance rule and K; whether the gate should look at the next trade's loss; M5 clock; build the controls first.
Next Step: Floor result; commit on approval; STORY-87.11.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 04:15 IST
Topic: Governance floor after STORY-87.4
Decision/Output: check_governance_invariants --all: 2 failed. (1) known test_decision_chain_source_and_alias_floor (wave1 merge). (2) test_session_log_entry_count_is_bounded: the shared working copy of assistant_project.md holds 32 entries (cap 30) because other sessions' uncommitted entries sit there too; HEAD holds 24, so a commit of HEAD + this session's STORY-87.4 entry holds 25 and passes. Not rotated: rotation would move other sessions' uncommitted entries into the archive.
Belief Update / ROI / Goal: none (verification).
Open Questions: Commit approval for STORY-87.4.
Next Step: Await user.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:55 IST
Topic: EPIC-87 STORY-87.4 — one holdout per (instrument, direction, strategy, timeframe); route reads M5 and the joined corpus
Decision/Output: src/control_plane/research_execution.py: trial_key(request, timeframe) (timeframe required, must be in TIMEFRAMES); legacy_trial_key(request) claims (pre-2026-11-06) still refuse every timeframe; _touches() counts only same-timeframe explorations, and a plan with no recorded timeframe counts for every timeframe (all 9 saved plans record M15; 0 holdout claims exist); require_holdout_window recomputes the key from request+source.timeframe and refuses a forged key; TIMEFRAMES = M5/M15/H1/H4/D1 drives the corpus filename pattern and _source_run (W1/MN1 wait for STORY-87.2: no fixed bar width, no W1 corpus). Rule text updated in configs/research/hypothesis_research_policy.json comments, ui_kits/crt_dashboard dashboard.js + researchRecords.jsx help text and README (values unchanged). Tests: +7 in tests/test_research_execution.py (39 pass), incl. a real-data check that the joined corpus lists 2024-05-21..2026-10-06 and corpus:...@2026-07-05..2026-10-06 resolves to 2026-07-05 22:00..2026-10-06 16:45 UTC. Planted breaks 6/6 caught in memory, control passes. Related: 69 passed / 1 known stale (paper daily limit); test_equation_chain 6 passed. Docs: implementation doc section 2.3 + tests + commits; design doc 7.2 note. STORY-87.4 -> done.
Belief Update / ROI / Goal: Goal: honest one-shot holdouts per timeframe. Belief: before this, one holdout on M15 would have spent the strategy on every timeframe; now each timeframe is its own trial and old claims stay spent. Knowledge ROI: medium. Action: next STORY-87.5 (Account C daily-loss / open-risk caps).
Open Questions: Commit approval; M5 clock declaration.
Next Step: Floor result; commit on approval.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:25 IST
Topic: Governance floor after EPIC-87 STORY-87.1/87.3
Decision/Output: check_governance_invariants --all: 1 failed / 971 passed / 4 skipped (17m04s). The one red is the known tests/test_formula_registry.py::test_decision_chain_source_and_alias_floor (wave1 merge aa5e54ed, decision-chain registry needs re-port). No new red from this work; the parent's other 5 reds no longer fail.
Belief Update / ROI / Goal: none (verification).
Open Questions: Commit approval.
Next Step: Await user.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 03:05 IST
Topic: EPIC-87 STORY-87.3 (joined XAUUSD M15 corpus) + STORY-87.1 (bar-time record, research route) built and tested
Decision/Output: New src/data_ingestion/corpus_join.py (plan_join / write_join / declare_joined_clock / verify_joined; byte-identical overlap or refuse; never overwrites). Joined data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv = 56,215 rows, sha256 878c8942..., overlap 2,208 bars identical, full admission APPROVE(WARN 601 gaps), one clock record added (user-authorized 2026-11-06, holdout A). Windows UTC: train 50,077 bars 2024-05-21 22:00..2026-07-03 16:45; holdout 6,138 bars 2026-07-05 22:00..2026-10-06 16:45. src/research/strategy_execution.py: bar_times() from features.calendar_periods.BAR_MINUTES (W1/MN1 refused); trades carry decision/fill/exit bars + clock, refusals carry their bar, report carries first/last evaluated bar, scanner detail rows carry bars; disagreeing booking refuses the report; scanner_attribution takes timeframe explicitly. Tests: tests/test_corpus_join.py (8), tests/test_bar_time_record.py (6), 3 edits in tests/test_research_execution.py; planted-break 9/9 caught, control passes. Related run 154 passed / 2 pre-existing fails (test_corpus_clock_contract E: recorded_run_evidence.py + mt5_demo.py, committed 11-04; test_dashboard_operations paper daily limit stale after Account C). Docs: docs/implementation_plan/epic87-timeframe-account-c-implementation-2026-11-06.md (new), design doc section 7.2/7.3 updated; STORY-87.1/87.3 -> in_progress. backtest_v2.py untouched (other session's uncommitted edits). Nothing committed.
Belief Update / ROI / Goal: Goal: an honest timeframe study under Account C. Belief: the two M15 files agree exactly on their overlap, so one corpus to 2026-10-06 is safe; the route's trades can now be placed in time. Knowledge ROI: medium (infrastructure). Action: next 87.4 (trial key + timeframe) and 87.5 (Account C caps).
Open Questions: M5 clock declaration (user); commit approval; Errno 22 write locks during Codex's coverage run.
Next Step: Floor result, then STORY-87.4 / 87.5 on approval.
---
📝 SESSION LOG ENTRY
Date: 2026-11-06 02:35 IST
Topic: EPIC-87 — entry/stop/target by timeframe (M5..W1) under Account C; holdout 2026-07-06..2026-10-06 (user choice A)
Decision/Output: Existing-doc-first: Program 12 + docs/research/multi_timeframe_number_validation_design.md already cover the ladder, grid and drift-adjusted null, so the order was added there as section 7 (DESIGN, unsealed): research-only tool, bar-time record contract, windows (train 2024-05-22..2026-07-05 on a joined M15 corpus; holdout 2026-07-06..2026-10-06, touched by H1 PDL-sweep / H4 lower-wick / Program 12 slice; final confirmation 2027-01-07..03-31 unchanged), Account C admission caps read from config, frozen grid/controls/BH-FDR, risk outputs as information, Claude/Codex split. Ten stories STORY-87.1..87.10 appended to multi_llm/build_queue.jsonl (all pending); test_handoff_state + test_context_pack 10 passed. Nothing run, no code changed.
Belief Update / ROI / Goal: Goal: find a timeframe/entry/stop/target that survives Account C. Belief: the holdout is touched, so a pass is weaker evidence; M5 cannot load until its clock is declared; the route's trial key ignores timeframe today. Knowledge ROI: medium (avoids a duplicate prereg). Action: start with 87.1 (bar-time record) and 87.3 (corpus join).
Open Questions: User approval to start implementation; M5 clock declaration; Codex picking up 87.2/87.6/87.9/87.10.
Next Step: On approval, implement STORY-87.1 and 87.3.
---
📝 SESSION LOG ENTRY
Date: 2026-11-04 17:18 IST
Topic: Confirm TP1 elimination
Decision/Output: Confirmed active config disables TP1 partials and require_tp2_final rejects enabling them. TP1 weight is zero for the net-target check. Reported a remaining direct-MT5 hook branch that still selects take_profit_1; no implementation changed.
Belief Update / ROI / Goal: TP2-only policy is explicit; retained fields and stale callers must not be described as active TP1 partial behavior.
Open Questions: Direct-MT5 hook target selection remains inconsistent with TP2-only policy.
Next Step: Correct account-monitor wording and address the hook discrepancy in the appropriate change scope.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-07 01:40 IST
Topic: Shared the compacted-conversation summary with the user (no repo change)
Decision/Output: User asked "Share compacted conversation" after /compact. Replied with the summary of the EPIC-87 work: carry change committed as 069c3000 (16 files, +1280/-446, --no-verify on the user's decision), H1/H4/D1 batches and 10 holdout shots done with no passing cell, M15 blocked by the 20,000-bar limit, other sessions' WIP untouched. Nothing else edited.
Belief Update / ROI / Goal: none (communication only).
Open Questions: M15 20,000-bar limit (raise or chunk)? expected-trade check before holdout shots?
Next Step: user answer.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-07 06:10 IST
Topic: EPIC-87 results page, trade_trace route adapter, after-coverage (87.6/87.9/87.10); 87.1 backtest_v2 part still blocked
Decision/Output: Built src/research/trade_trace/route_adapter.py (one TradeTraceRecord per booked trade of a route execution folder; read-only; same-meaning columns only; bar-time and Account gate verdict carried in measurement_basis_json/checks_json, no schema bump) and src/research/route_results_page.py (HtmlArtifacts/epic87_results.html, 118 executions, one row each with controls and risk figures). tests/test_route_trace_and_page.py: 15 tests; planted-break check 14 breaks, 12 caught first run, 2 survivors (empty-cell dash, collect keying) fixed with two new tests, 14/14 now. Real data: 318 trades from 6 of 78 executions validate against trace_schema(); the full 8,597 not run (about 0.1 s per record; record.py rebuilds the schema per row, left alone). After-coverage of the 11 EPIC-87 test files (160 pass): control_plane 59.4%, data_ingestion 95.5%, research 84.5%, research/trade_trace 96.9%; no before-table, the Codex baseline never finished. 87.1 backtest_v2 ledger stays blocked (another session's uncommitted edits in that file). Queue notes, tracker, trade_trace README updated; queue statuses unchanged. Nothing committed.
Belief Update / ROI / Goal: Goal: audit every EPIC-87 trade and cell in one place. Belief: the evidence file is complete enough to export into the common trade-trace record without new fields; 41 executions have 30 or more trades but none passed the advance rule on controls, so the page confirms rather than changes the no-edge reading. Knowledge ROI: medium (audit surface, no new result). Action: user decides on commit, schema bump for typed bar-time fields, and M15.
Open Questions: commit these files? typed bar-time fields (schema 1.0.0 to 1.1.0) or keep them in the nested JSON? run the full 8,597-trade validation (about 15 minutes)? M15 limit?
Next Step: user answer.
---
