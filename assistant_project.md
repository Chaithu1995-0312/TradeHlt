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
Date: 2026-11-17 (IST)
Topic: Schema 11.0: seven vector slots carry the common meaning of their names (user: semantic equivalence is a hard constraint, no parity needed, one update, go ahead with all rules) — F-133
Decision/Output: Three earlier commits landed first (ef2fc889, d70fd892, 7ceb6a4c; floor 973 passed on the two governed ones; the first attempt was refused by the session-log cap and the log was rotated). Then the alignment. CODE: new `src/features/structure_events.py` (FM-306 structure_break_event = transition of the FM-057 state, FM-307 structure_bias, FM-308 break_of_structure, FM-309 change_of_character, FM-310 level_retest_flag, FM-311 retest_depth); `structure_sequence.swing_sequence_extreme_states` (FM-304 / FM-305 higher_high / lower_low as swing-sequence states); `derived_math.retest_depth_level`; `features/smc/mitigation.py` rewritten as the failure-swing order block (FM-312 / FM-313), the old body-zone code moved unchanged to `features/smc/ob_body_zone.py` (FM-078 / FM-100); `feature_pipeline` and the online twin `causal_structure_series` both call the shared functions; `SCHEMA_VERSION` 10.0 -> 11.0 (79 slots, same names and order); `bar_structure_snapshot._choch_block` no longer recomputes FM-083 from a slot that is now an event; meaning plane: MKT-C01 reads `_close_beyond_swing`, MKT-Z05 calls the body-zone finder, C7 comparators for slots 22 / 47 written for MKT-E02 / MKT-E13. REGISTRY: ontology FM-304..313 added with `semantics.common_meaning`, FM-055/056/057/083/095/078/100 retired from the vector (definitions kept); concept MKT-Z07 mitigation_block added, MKT-E02 / MKT-E13 gained producers, divergences given `decided_in` + `resolution`; REP shard re-pointed (22 -> MKT-E02, 47 -> MKT-E13, 51 -> MKT-Z07; higher_high / lower_low to `unmapped`, pin updated); fm_review_ledger name overlaps; schema_version_registry + storage-contract marker; identity tokens; feature_pipeline.py source pins re-pointed; definition pages regenerated. READER REVIEW (user instruction): S10 read higher_high / lower_low as the bar trading beyond the swing; it now reads the sweep direction (`liquidity_sweep` sign). CORRECTIONS to what I told the user before coding: no new slots (higher_low / lower_high already existed as FM-121 / FM-122); the breaker needed no change; the resolver's internal retest_flag keeps its rule. CHECKS: `tests/test_structure_events.py` (rules, one break definition vs the zone finder, batch = twin, slot binding) passes; validate_registry [] ; semantics validate_all [] ; review ledger [] ; GREEN_FLOOR run on the changed tree: 966 passed, 2 failed, 5 errors — the 5 errors were my derived-math fixture (fixed, 9/9), the 2 failures are in files I did not write (`docs/governance/change_contracts.json` count 25 vs 24; `src/retrieval/session_chunking.py` has a syntax error and trips the corpus-read lint) — ANOTHER SESSION IS WRITING IN THIS TREE (files stamped 2026-11-17 00:38-01:32: `src/retrieval/session_*.py`, `src/retrieval/config.py`, a `CH-session-rag-ingest-20261117` manifest). Slice measurement (last 3,000 rows of data/mt5/XAUUSD_M15.csv, 2,922 after warmup): 296 break events = 164 continuation + 132 reversal; level retest active on 48.7% of bars; mitigation block present on 54.0%.
Belief Update / ROI / Goal: Goal: a feature vocabulary the user can combine into strategies without name traps. Belief: the seven names now state what the code computes, with one break definition under BOS, CHoCH, retest and the zone finders; the repo's own concept registry already held the common CHoCH (MKT-E13) without a producer, so the gap was a missing binding more than a missing idea. Knowledge ROI: medium (no edge claim; counts only). Action: commit once the tree's floor is green; do not touch the other session's files.
Later the same turn: (a) user instruction — S10 must read a key whose meaning equals its rule; done (sweep direction), strategy tests 286 passed, 2 failed in `test_epic84_lf_strict.py` (pip value for an unknown pair, code not touched; not checked against HEAD, UNVERIFIED as older). (b) FM-055 / FM-056 stay computed as the non-vector columns `high_beyond_swing_high` / `low_beyond_swing_low`, and the independent swing oracle (`tests/helpers/fc1a_swing_oracle.py`) compares against those and `close_beyond_swing`. (c) Wider run of the 100+ test files that name a changed slot: 366 failed / 1810 passed; the frequent error messages do not name this change (lambda arity, dict compares in `test_gd004_gd005_identity_closure.py`, missing calendar, PermissionError, resolver `retest_flag_e01` supply); the ones that did name it were fixed (derived-math fixture, oracle parity, sweep-mode retest test, integration checks). The rest were NOT separated against HEAD (stashing was unsafe with another session writing) — UNVERIFIED as pre-existing. Known stale after this change and not repaired: `scripts/analysis/feature_dag_structural_certification.py` and its test certify FM-055/056/057 by slot name; `tests/test_resolver_metadata.py` / `tests/test_feature_surface_query.py` pin stateful-name sets. (d) FINAL GREEN_FLOOR on the finished tree: 971 passed, 2 failed, 4 skipped — both failures are the other session's files (`change_contracts.json` 25 vs 24; `src/retrieval/session_chunking.py` syntax error in the corpus-read lint). Nothing committed: the commit hook runs the same floor on the whole working tree.
Open Questions: who is running the session-RAG change, and when will it be floor-green (the commit hook runs the floor on the whole working tree); whether to align the resolver's retest_flag, add once-per-level break consumption, and bind MKT-E14; effect on trades is UNMEASURED (no backtest run).
Next Step: user decision on committing while the other session's files are red; then a short XAUUSD window backtest on schema 11.0.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: User said "Continue"; recheck of the commit blocker
Decision/Output: No code change. At 07:58 the two floor tests still fail (`tests/test_construction_protocol.py::test_contracts_registry_wellformed`, `tests/test_corpus_read_lint.py::test_floor_is_green`). Cause unchanged and not from this session: `docs/governance/change_contracts.json` (uncommitted edit, 25 classes vs the test's 24) and untracked `src/retrieval/session_chunking.py` (syntax error at line 160), last written 01:22-01:32, so that session appears to have stopped mid-change. The schema 11.0 change is complete in the working tree and uncommitted; the pre-commit hook runs the same floor on the whole tree, so a normal commit is refused until those files are finished, moved, or the hook is skipped by the user's explicit choice.
Belief Update / ROI / Goal: Goal: land schema 11.0 without touching another session's work. Belief: the blocker is an abandoned or paused change, not this one. Knowledge ROI: low. Action: ask the user which way to commit.
Open Questions: finish / park the session-RAG files, or commit with the hook skipped?
Next Step: user decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Schema 12.0 - audit of active FM entries against common trading meaning; two renames and one re-rule (F-134)
Decision/Output: Audit of 164 active FM entries found about 9 not aligned. User approved plan: `trend_strength_z` -> `ma_slope_z` (FM-064) and `liquidity_pressure_score` -> `liquidity_proximity_score` (FM-026), values unchanged, old names decode through `SCHEMA_V11_ALIASES`; `sideways` = range-bound, FM-314 (FM-123 retired from the vector). By-position check on 2,922 XAUUSD bars against committed 11.0: only slot 74 differs; sideways 42.3% -> 22.3% (583 bars 1 -> 0, none 0 -> 1). `atr` rename (FM-041, ATR/close under an ATR name) deferred: about 230 files and the key means absolute ATR on the CRT-engine rail.
Belief Update / ROI / Goal: Goal: slots that mean what their names say. Belief: renames are cheap where the token is unique and expensive where one word is used for two quantities. Knowledge ROI: high. Action: floor run, then commit explicit paths.
Open Questions: do the `atr` rename as its own change, or leave it documented?
Next Step: floor result, commit, user decision on `atr`.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Schema 13.0 - slot `atr` renamed `atr_relative` by rail; ZoneGate decodes value-preserving renames (F-135)
Decision/Output: User approved the plan (name `atr_relative`, bare `atr` = price-unit ATR and not an alias of FM-041, work by rail with a guard test). FM-041 renamed in place; pipeline column and the canonical readers (planner, gate intelligence, live feature store/hook/feeder, strategies, engines, msip, regime cluster, training, research adapters, DAG/certification scripts) re-pointed; CRT-engine, trade-record and BitNet legacy6 inputs keep `atr`. `eqh_level`/`eql_level` registry dependency corrected to `atr_absolute`. `tests/test_atr_name_guard.py` pins the 22 files that may still use the literal key. By-position check on 2,922 XAUUSD bars: all 79 slots identical. Found: the live ZoneGate refuses a registry naming absent features, and the local git-ignored registry names the old names, so the 12.0 renames had already broken its load; `engines/live_engine.py` now decodes SCHEMA_V11/V12 renames and still refuses every other absent name. Test comparison against a copy of the committed tree: remaining differences are environment-dependent (permission-denied dir at repo root, CRLF source-hash binding, equation-doc card count, stale resolver fixture), not this change.
Belief Update / ROI / Goal: Goal: slots that mean what their names say. Belief: a rename is only safe if each reader is classified by which rail feeds it, and a name pinned in a model artifact needs a decode path. Knowledge ROI: high. Action: governance floor, commit explicit paths.
Open Questions: remap or retrain the zone registry itself? Wilder vs simple-average ATR stays a recorded variant.
Next Step: floor result and commit.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Discussion - ZoneGate rename decode (F-135), verified against files and tests
Decision/Output: Verified: active config points at `models/zone_registry_v4_2026_07.json` (git-ignored by `/models/*`), whose feature_order names `trend_strength_z`, `atr`, `liquidity_pressure_score`; the staged `live_engine.py` decodes them via SCHEMA_V11/V12 aliases and still refuses the v3 `models/zone_registry.json` (macd_hist, wick_size). Corrections: (1) a test DID catch the break - `test_registry_feature_order_matches_live_schema_today` fails now locally on those 3 names (raw-name check, not decoded); it skips in CI because the file is git-ignored. (2) `test_schema_is_v4` fails on a stale version pin (9.0 vs 13.0), unrelated. Zone tests: 2 failed / 27 passed. Hazard: decode lets a live name win over the alias, so if a future slot is named bare `atr` (FM-074, price units) a v12 registry would silently read price-unit ATR; decoding should key on the registry's own schema_version. No files changed except this log.
Belief Update / ROI / Goal: Goal: the live gate starts and scores the trained quantities. Belief: tests that skip when a git-ignored artifact is absent never guard CI; a name-based decode is safe only while old names are never reused. Knowledge ROI: medium. Action: user decides on the three follow-ups.
Open Questions: update the pinning test to the decoded order, or remap the artifact? Key decode on registry schema_version?
Next Step: user decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: LLM lookup closure design
Decision/Output: Created docs/implementation_plan/llm-lookup-closure-contract-2026-11-17.md and governance manifests. Documentation checks: 17 passed, 1 warning. Completion validation blocked by existing source/config changes. Instruction files were not replaced.
Belief Update / ROI / Goal: Goal: 100% evidenced lookup closure. Open debt must remain in the denominator.
Open Questions: Implementation decisions are listed in the document.
Next Step: Review the contract, then inventory required assertions.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Lookup closure contract review and assertion inventory
Decision/Output: Recorded 11 review findings and generated 11,264 candidate subjects with 26,254 unassessed obligations. Documentation checks: 17 passed; inventory integrity passed. Whole-workspace completion blocked by existing changes.
Belief Update / ROI / Goal: Goal: 100% evidenced lookup closure. Enumeration does not certify meaning.
Open Questions: Ten scope gaps and denominator review remain open.
Next Step: Register assertion classes and atomize the candidate obligations before freezing the denominator.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Test organization — P0 baseline, P1 pilot, P4 navigation (CH-test-organization-pilot-20261117)
Decision/Output: Static scan of the 562 root test modules (50 carry other sessions' uncommitted edits; every module has some literal-path reference, mostly historical). Moved 6 isolated research.zone_mapping tests to tests/research/ unchanged; 8 collected / 8 passed before and after, node IDs identical after prefix normalization. Updated 6 rows in docs/CODEBASE_SEMANTIC_NAMES.md. Added tests/README.md; corrected docs/reference/testing.md (file count, pythonpath ".", root conftest fixtures, CI exists). Record: docs/implementation_plan/test-organization-migration-record.md. Doc floors 17 passed; impact APPROVED; completion BLOCKED by other concurrent src/config work only.
Belief Update / ROI / Goal: Goal: tests findable by subsystem. Belief: most root tests are tied to active path consumers (GREEN_FLOOR, ownership-matrix builders, geometry census), so batches must update those in the same change; tests/governance/ and tests/semantics/ are directory selectors in GREEN_FLOOR, so moving tests there changes the gate. Action: pick P2 batches by consumer set, not by name.
Open Questions: No change class covers test relocation (DOCUMENTATION_ONLY used as the guard; change_contracts.json has another session's edits). Exhaustive ownership + full collection baseline still needed per P2 batch.
Next Step: P2 batch selection once the concurrent uncommitted test edits are committed.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Assertion classes and requirement atomization
Decision/Output: Registered 13 lookup assessment classes; decomposed 26,254 obligations into 104,085 unique atomic requirements. Structural checks and eight negative controls passed. Whole-workspace completion remains blocked by existing changes.
Belief Update / ROI / Goal: Goal: 100% evidenced lookup closure. Structural atomization does not certify semantic completeness.
Open Questions: Independent decomposition review, applicability, set expansion and scope gaps remain open.
Next Step: Review template completeness and expand set-valued requirements before freezing the denominator.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Lookup template review and set expansion
Decision/Output: Reviewed 55 template groups; amended 36 and expanded 64,255 source-linked candidate members. Artifact audit and eight negative controls passed. Whole-workspace completion remains blocked by existing changes.
Belief Update / ROI / Goal: Goal: 100% evidenced lookup closure. Source observations do not certify semantic membership.
Open Questions: 53,524 collection requirements unresolved; independent signoff, sentence atoms, applicability and scope gaps remain open. Denominator NOT_FROZEN.
Next Step: Establish finite universes for unresolved collection families, then obtain independent completeness and applicability decisions.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Schema 13.0 committed (d8c486a4)
Decision/Output: Committed the atr -> atr_relative rename with the hook floor at 973 passed / 0 failed after fixing decision-chain source pins, an FM-041 self-alias, three geometry-census occurrence ids (reviewed adjudications carried over), three review-ledger records and a definition page. Committed with an explicit path list because another session had staged six test-file moves and edited this log; those stay untouched and uncommitted.
Belief Update / ROI / Goal: Goal: slots that mean what their names say. Belief: all four named slots are now aligned; trade effect unmeasured. Knowledge ROI: medium. Action: report.
Open Questions: remap or retrain the local zone registry; run a backtest on schema 13.0.
Next Step: user decision.
---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Pilot committed (65ed96ad); FRC-401 hybrid_alpha fix; session log rotated; remaining non-Codex batches committed
Decision/Output: User: commit the pilot and every non-Codex change, then "fix the hybrid_alpha retrieval failure too". 7518e3ea removed hybrid_alpha/structural_boost from RetrievalConfig while VectorStore.hybrid_search still reads them (AttributeError; 2 red tests in test_retrieval_pipeline, pinned by strict xfail FRC-401). Restored both as required fields with the literals that ran before (0.7 / 1.5) in build_default_config; FRC-401 xfail removed (precedent c9a0c8c0). TestVectorStore + FRC-401/403 pass. Batch-1 commit was refused by the hook: 32 log entries > 30 cap; rotate_session_log.py archived 12 (2026-11-15..16). test_epic84_lf_strict pip-value reds (2) are pre-existing and unrelated. Five files that differ only in line endings were not committed; userinvestigation parquet results left out (generated data).
Belief Update / ROI / Goal: Goal: retrieval works on its declared config. Belief: the optional dense path had been broken since 7518e3ea; lexical path unaffected. Knowledge ROI: low-medium. Action: done.
Open Questions: session-RAG ingest is committed but unfinished (manifest promises truth_tier/retriever/claude_integration edits and two test files that do not exist).
Next Step: finish or park session-RAG ingest.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: F-131 live FeatureStore level book carried across bars; training/live parity probe ported from origin/claude/happy-carson-hkmu2c
Decision/Output: Merge review of the remaining unmerged branches for semantic alignment (user: hard constraint). happy-carson feature_contract.py, model contract gates and consumer_graph.py NOT ported: features/semantic_equivalence.py (ontology contract, evaluate_artifact_binding, require_artifact_compatible on Gaussian/BitNet/TradeNet loads) already covers them and a second contract hash would be split-brain; causal swings/vol regime already present (FC1-A). Ported only scripts/analysis/training_live_parity.py (SCR-535), adapted to corpus_store, schema v8 and feeder v3/v5 aliases, live store warmed with the batch warm-up bars, session compared through the FM-052 encoder. It found a real divergence: live FeatureStore rebuilt the nearest-active-level book (FM-025/026) from its 1,000-bar ring and forgot still-active older levels (9 of 2,922 XAUUSD bars). User authorized the fix. FeatureStore now carries LiveSweepState in both sweep modes, computes FM-025/026 via causal_structure.liquidity_from_levels (shared with the batch series), and gains warm(). XAUUSD M15 last 3,000 bars: 10 -> 0 of 79 features differ. Floor tests/test_training_live_parity.py 4 passed. 19 reds in the touched-area test files are all pre-existing (same set on HEAD 3e6866c8, replay-cert checked by swapping HEAD sources back). feature_math_lint NEW 0.
Belief Update / ROI / Goal: Goal: live trades on the same feature meanings the models were trained on. Belief: live liquidity features silently diverged from batch once a level outlived the ring; now equal on the measured window. Knowledge ROI: high (latent live/paper defect, no backtest impact). Action: keep the probe as the alignment gate for the live boundary.
Open Questions: before the first sweep batch publishes candles_since_sweep as NaN (F-128) while live LiveSweepState publishes 0.0 (pre-existing reds in tests/test_e01_sweep_semantics.py) - which side is intended; encode_session_ordinal maps numpy integer scalars to -1; feature-layer freeze pin has drifted on all 9 pinned files (pre-existing); live hook startup does not call FeatureStore.warm() yet.
Next Step: user decision on the candles_since_sweep before-first-sweep meaning; wire warm() into live startup if wanted.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: F-131 follow-up: user decisions recorded; session encoder accepts numpy integers
Decision/Output: User decisions recorded in docs/current-findings.md F-131 and memory: (1) candles_since_sweep before the first sweep is PENDING IMPLEMENTATION - batch NaN (F-128) vs live 0.0 left as is; to be calculated later with probabilities/permutations over numeric possibilities on the GPU route; (2) live is a continuation of the backtest and may consume values from available history (warm() startup wiring not done); (3) tests fixed at last. Defect fixed: features.session_classifier.encode_session_ordinal returned -1 for numpy integer scalars (batch int8 FM-052 column) while the same Python int encoded correctly; now accepts numbers.Real, booleans/None/out-of-domain still -1. Probe workaround removed. Session-area tests: same 5 pre-existing reds on HEAD and after (calendar attrs / broker_static config), 165 passed.
Belief Update / ROI / Goal: none (mechanics + recorded decisions).
Open Questions: live startup wiring of FeatureStore.warm(); candles_since_sweep GPU calculation; pre-existing reds deferred to the end.
Next Step: as the user directs.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: F-132 merge of the three unmerged phase changes found in other worktrees (user: "All 3")
Decision/Output: (1) wp85-lf CH-crt-canonical-ema-20261021 hand-ported onto the current engine (git apply --3way; engine conflicts resolved by hand; docs/registry conflicts: both-sides-kept for added sections, our text kept where both edited): CRT soft confirmation consumes canonical FM-043/FM-044 via BarFeatureFrame/EngineState.bind_canonical_emas, no local EMA recurrence, missing/non-finite EMAs reject; BEHAVIOUR CHANGE. Measured decision-input size (scripts/analysis/crt_canonical_ema_f_mom_delta_probe.py, SCR-536, XAUUSD M15 last 3,000 bars): spread sign agrees with old EMA(2/5) on 66.6% of bars, mean f_mom 0.14 -> 0.23-0.26. No active-config backtest ledger comparison (full-corpus runs barred; a window-limited run was not possible: no slice option, the W2026-09-21 corpus record lacks a clock identity, the old tree lacks the data files). Decision-chain producer pins (77) and 3 source-surface hashes re-stamped. The wp85-lf completion manifest was NOT copied (stale repo_state_hash); the impact manifest was. (2) fundednext-flow stop-gap fills (SEM-016 adverse fill on the research route) applied; 44 tests pass. (3) crt-equation-candidate handover levels were already in semanticos_impl (20f9458d); regression test added. Rest of the worktrees reviewed: already merged, stale, or experiments (claude-s1/s2 ACTIVE_VERSION switch deliberately not taken).
Belief Update / ROI / Goal: Goal: one flow, one meaning per measurement. Belief: CRT confirmation momentum and the feature layer now read the same EMA; the change is large at input level and its trade effect is unknown. Knowledge ROI: high. Action: measure the ledger effect before relying on the new confirmation scores.
Open Questions: ledger/trade effect of canonical EMA on the active config; pre-existing reds (decision-chain registry/audit 7, geometry census, knob triage, e01 sweep, freeze pin); stashes not reviewed; nothing pushed.
Next Step: user decision on how to measure the ledger effect (slice option or clock-identity record for a short corpus).
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: Active account switched C -> D (user: "Account D funded next is final"); tests isolated from the operator's kill-switch file
Decision/Output: (1) Active config v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11: capital_management.active_account "C" -> "D"; accounts.D added (FundedNext Stellar 2-Step 6K Phase 1: target $480, daily loss $300, max loss $600, 5 min trading days, 365 days standing in for no time limit, EAs not allowed, reward share 0.80), same values as configs/research/accounts/account_d_stellar_2step_6k.json. User-side limits copied from C (stop $90 = 0.15 of the trade, min net 0.15, day 4.5%, open risk 1.5%, tax 0.0): ASSUMED until the user confirms them for D. Edited in place (capital_management is outside params; no new version, ACTIVE_VERSION unchanged). Account C stays declared. (2) docs/governance/config_unit_registry.json: 4 unit rows for accounts.D. (3) tests/test_firm_rules.py: the active-account test now expects D and still checks C resolves to the free trial. (4) tests/conftest.py: autouse fixture points core.ultron_risk_gate._KS_STATE_PATH and uat.safety_state.DEFAULT_PATH at a per-test tmp file. Cause: logs/kill_switch_state.json holds an operator halt (trip_ts 2026-11-12, operator local-dashboard-operator); gates built in tests read it and rejected with kill_switch_active, and tests wrote resets and consumer rows into the real file. Measured on 11 account test files: 62 failed / 102 passed before, 2 failed / 233 passed after (12 files, test_dashboard_operations added); real file byte-identical across the run. The halt itself was not cleared. Remaining 2: test_equation_chain walk_cards 10 vs 9 (failed before this session); test_dashboard_operations::test_paper_daily_limit_uses_isolated_risk_state expects a 1% gate limit to reject but the account's 4.5% replaces it (same for C and D; not run before the change, so pre-existing is inferred, not measured). Nothing committed. No backtest run.
Belief Update / ROI / Goal: Goal: pass the FundedNext account the user will actually buy. Belief: the goal row now reads Phase 1 of Stellar 2-Step ($480 = about 5.3 full wins at $90, no 14-day clock), so trade count per window matters less than under the trial and the binding rules are the two loss limits plus 5 trading days. Knowledge ROI: medium. Action: confirm D's own limits, then pick the pending work that serves D.
Open Questions: D's stop / daily cap / min-net values (copied from C); Phase 2 and funded stage are not read by any code; firm_rules has no way to say "no time limit" (365 stands in); the operator halt on disk is still set; build_queue has 533 pending stories and no order was given; another session's F-132 work is staged in this checkout.
Next Step: user confirms D's limits and names which pending group to finish first.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: D's limits confirmed; repeated asks gathered from the typed-message archive for a design/implementation gap discussion
Decision/Output: User confirmed account D's own limits are the same as C (config comment updated; no value changed). Read the 1,271 substantive hand-typed user messages (July to 16 Nov 2026, from the Claude Code transcripts; 1,941 total, 1,796 after removing repeated long texts) and counted recurring asks by keyword: other-LLM handoff 105 msgs / 39 sessions; update an HTML page or artifact 83 / 42; entry-SL-TP calculation 60 / 33; recap (walk me through, done vs pending) 44 / 33; "I remember we built X" 29 / 20; no defaults or hardcodes 35 / 27; short-window run 35 / 26; single source / duplicate producers 35 / 21; link setup to walk or oracle to find the profitable point 36 / 20; commit only mine / no-verify 28 / 18; run id or which code made the run 23 / 17. Counts are keyword matches, not hand-labelled. Discussion given in chat only; no design, doc or code written for it.
Belief Update / ROI / Goal: Goal: pass account D. Belief: most repeated work is not missing trading logic; it is missing operating surfaces (short-window run, run record, status, handoff, working commit hook) plus one research loop repeated at least five times with a null each time. The 533-story queue is mostly file-coverage stories and does not target these. Knowledge ROI: high. Action: wait for the user's order of gaps before building.
Open Questions: which gap first; whether coverage stories are parked; what the edge search should change under D's no-clock rules.
Next Step: user picks the order.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: Order agreed; coverage stories parked; account D pass odds simulated; backtest CLI gains --start/--end
Decision/Output: (1) multi_llm/build_queue.jsonl: 130 file-coverage stories set status "parked" (fields parked_from_status + parked_reason added; only those lines rewritten). Kept: "Run/Trace Coverage Spine" (run identity, item 2 of the order) and "Coverage: CI & Governance-Hook Drift Check" (hook, item 3). Queue now 405 pending / 130 parked / 84 done / 12 in_progress / 1 testing / 1 open; queue tests 18/18 pass. (2) core.firm_rules.simulate_pass on account D through the repo's own account_limits_usd (scratch script, nothing written): win +$150 / loss -$88 (2026-11-14 ledger sizes), break-even 37%, 20,000 runs, 3,000 trading days standing in for no time limit. Phase 1 pass / Phase 2 pass / both: p=0.333 30.4% / 39.9% / 12.1%; p=0.37 45.9% / 54.3% / 24.9%; p=0.40 58.9% / 65.1% / 38.4%; p=0.45 77.1% / 79.8% / 61.5%; p=0.50 88.4% / 89.6% / 79.2% (1 trade a day; 3 a day slightly lower). 0% breach in every cell: the own gates stop trading first, so every non-pass is "stuck at the $5,490 floor". (3) New src/data_ingestion/corpus_window.py (derive_window, WindowError): the dashboard Backtest Lab's window rule moved unchanged out of control_plane.backtest_lab_api.prepare_launch, which now calls it. backtest_v2 CLI: --start/--end (both or neither, YYYY-MM-DD, single file only) cut the window into data/slices/ with the parent sidecar, recorded in the run's overrides. One-month XAUUSD run (2026-04-21..05-21): 2,186 rows incl. 78 warmup, 63 s wall, 0 trades; summary firm_goal row reads Stellar 2-Step Phase 1 ($480, 5 days, 365-day period). tests/test_corpus_window.py 6 new; with test_backtest_lab_api 17 pass.
Belief Update / ROI / Goal: Goal: pass account D. Belief: with no time limit, D is passed by win rate, not trade count. At the measured every-bar 2R rate (~33%) Phase 1 passes 30% of the time and both phases 12%; break-even 37% gives 25%; 45% gives 62%. A real edge of a few points of win rate is worth more than any throughput work. Knowledge ROI: high. Action: short-window runs now take about a minute, so the edge search can iterate.
Open Questions: the run identity names the slice's sha, not the parent corpus (the parent is only in the slice sidecar and the config dump); governance floor result pending at time of writing; nothing committed.
Next Step: item 2, one run record naming config, code, data and parent corpus.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: Committed 5bf64a68 (hook ran, floor 973 passed); run manifest gains a provenance block
Decision/Output: (1) Commit 5bf64a68 on semanticos_impl, 12 files, made with the pre-commit hook running (no --no-verify): green floor 973 passed / 4 skipped in 12m42s. So item 3 (the hook) runs on this machine today; the earlier Python 3.14 failure did not reproduce. (2) backtest_v2 run_manifest.json gains `provenance` (BacktestRunner._run_provenance): code.git_head + code.tree_dirty (same probes as the layer trace header), cli_overrides, and window = parent corpus identity/sha/path + window range + selection rule read from the slice's .parent.json, with sidecar_matches = sidecar bound to the bytes the run read. Outside the CRT seal (seal covers identity + artifacts only). Real windowed run (2026-04-21..05-21): git_head 5bf64a68, tree_dirty true (other sessions' WIP in src/config_layer), parent XAUUSD_MT5_PHASE1_20260521 sha 4d73f5ce.., sidecar_matches true. CLI selection_rule now says "no grid alignment" under htf_clock_basis=calendar (it wrongly said "aligned to the 16-bar grid"; the dashboard's sentence still says that). 3 tests added to tests/test_corpus_window.py. backtest_v2.py hashes re-stamped again in market_ontology.yaml after checking the producers' AST and reference are unchanged; validator [].
Belief Update / ROI / Goal: Goal: pass account D. Belief: a run can now be traced back to its code commit, its command, and the full corpus behind a window from one file. Knowledge ROI: medium. Action: item 4, one generated status page.
Open Questions: run_ids still three per run (F-101, recorded not fixed); dashboard selection sentence has the same alignment wording error; tests for this change still running at time of writing.
Next Step: commit this, then item 4.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: Item 4 — the generated status file (context/02_CURRENT_STATE.md) shows account, queue status and latest runs; regenerated after a month stale
Decision/Output: Committed 747aa276 (provenance block; hook floor 973 passed). Extended scripts/context/build_context.py (the Compile generator) instead of a new page: 02_CURRENT_STATE now adds the active account and its firm rules (read from the active config), queue counts by status plus every in_progress/testing/open story, and the newest 5 backtest runs under results/ (run id, bars, trades, config, git head, dirty, window parent; from run_manifest.json). Fixed: "Recent SESSION LOG" took the last 5 blocks by file position, but assistant_project.md is not in date order (merged worktrees leave 11-14/11-15 blocks below 11-16 ones), so it showed 11-14 entries; now sorted by the Date field (stable). Labelled NEXT_10_STEPS as queue order, not checked against code. Regenerated all context/*.md (last built 2026-10-18: named v2_htfcrt_2026_08 and branch lane/wp85-la). Context/handoff/pack tests 18 pass.
Belief Update / ROI / Goal: Goal: pass account D. Belief: one Compile now answers "where are we" (account, active work, latest runs) without re-deriving it each session. NEXT_10_STEPS still lists July stories (STORY-2.x/3.x) that are likely done; the queue's own statuses are stale, so the list is only as good as the queue. Knowledge ROI: medium. Action: item 5 (one candle-to-sized-trade path under D) after the user's go.
Open Questions: whether to audit the July pending stories against code so NEXT_10 is real; the 5 newest runs carry no git head (made before provenance existed).
Next Step: commit, then item 5.
---
📝 SESSION LOG ENTRY
Date: 2026-11-16 (IST)
Topic: Audit of the 34 July-era pending stories (epics 2-9) against the code
Decision/Output: Committed c7a9be53 (status file). Audited the 34 stories still pending in epics 2-9 of multi_llm/build_queue.jsonl. Their acceptance criteria only check the story record itself, so each was judged on whether the work it names exists in source. Verdicts written onto each story as audit_2026_11_16 {verdict, evidence}: DONE 8 (2.1 Ultron reads capital_management via AccountRules; 2.3 gate_intelligence wired on the live rail, defects = F-113; 2.4 StrategyOrchestrator runs in backtest since F-126 and EngineRunner reads consensus; 2.5 FusionEngine reads regime_fusion_weights; 3.1-3.4 framework registry, seed, query, report exist) -> status done. SUPERSEDED 1 (2.2: data_ingestion section is now read by historical_fetcher and dashboard_api; removing it would break them) -> status superseded. NOT_DONE 21 (3.5-3.6, 4.1-4.4 domain layer, 5.1-5.4 styles, 6.1-6.5 n8n, 7.1-7.3 Claude gate, 8.2 PortfolioAllocator, 9.3-9.4): files they create do not exist; left pending. UNCLEAR 4 (8.1 no Ultron enable flag exists, Ultron is live-rail only per F-103; 8.3 see below; 9.1/9.2 no checkable condition): left pending. Status file regenerated; NEXT_10_STEPS now starts at STORY-3.5.
Belief Update / ROI / Goal: Goal: pass account D. Belief: none of the 21 not-done stories touches the account D trade path; they are architecture ideas from July (domain classes, style classes, n8n, Claude gate). Possible TruthConflict: F-008 says drift is detected but not acted on, citing the live hook only; backtest_v2 now pauses entries on HARD drift (feature_monitor.drift_regime_pause_enabled true on the active config) while the live hook still only logs. Not edited; scoping a VALIDATED finding needs the user. Knowledge ROI: medium. Action: user decides whether to park the 21 and whether F-008 gets a rail scope.
Open Questions: park the 21 not-done July stories; scope F-008 to the live rail.
Next Step: user decisions, then item 5.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-17 (IST)
Topic: Design discussion -- one authority for walk/first-touch/time-to-target (forward_walk, multi_tp_walk, timing_reconstructor, ZONE-X)
Decision/Output: Discussion only, nothing written but this entry. Census: forward_walk imported by 70 files, multi_tp_walk by 38; semantics/trading/outcome.py (TRS-08) already wraps both; reference_walker and gpu/barrier are deliberate twins. Re-implemented walks that import neither kernel: src/replay/timing_reconstructor.py (callers early_invalidation_ab, early_invalidation_exectrade_ab, build_pattern_library; its test is in GREEN_FLOOR), scripts/research/opportunity_scanner.py _simulate, scripts/research/zone_x_o4_gap_study.py stop/target loop; more candidates not read (tools/h4_long_holdout, xau_1009 scripts, excel trace walk_plan_outcome, state_entry/evaluate _walk_synthetic). horizon_excursion has reached_2r but only bars_to_first_1r. DOC_DRIFT found, not fixed: timing_reconstructor docstring says opportunity_scanner shares it; the scanner has its own _simulate (:60). Proposed: one level-touch function beside horizon_excursion, a bar-window time layer (F-098 open time, F-120 UTC), optional print refinement, timing exposed through TRS-08, copies migrated to wrappers with parity proof, old bodies archived.
Belief Update / ROI / Goal: Goal: one walk authority so research and validation cannot drift. Belief: the kernels already exist and are certified; the drift is in three-plus private copies and in the missing first-touch-time output. Knowledge ROI: medium. Action: wait for user decisions.
Open Questions: kernels touched or not; migration scope; timing_reconstructor trailing parity; print data source (none found).
Next Step: user answers the design decisions.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: One walk authority implemented (forward_walk.py) + three walk copies migrated + CLAUDE.md §3.5 lookup
Decision/Output: User approved the recommended design. forward_walk.py: bar loop moved unchanged into _walk; new walk_prices (explicit price levels, returns PriceWalk: outcome, stop_level, exit_price, gapped), level_touches (exit-agnostic first touch of any R level; bar, index, gap, order vs -1R stop), touch_window (bar -> elapsed window), refine_with_prints (exact time from prints, None = unresolved); horizon_excursion is now a view over level_touches. TRS-08 measure_outcome gains optional touch_levels_r -> Outcome.touches (not identity-bearing). Migrated to walk_prices/level_touches: src/replay/timing_reconstructor.py simulate_with_timing, scripts/research/opportunity_scanner.py _simulate, scripts/research/zone_x_o4_gap_study.py first_passage_stop_events; pre-edit copies (== HEAD) in archive/retired_walk_copies_2026-11-18 with MANIFEST.csv rows + ARCHIVE_INDEX entry. DOC_DRIFT fixed: timing_reconstructor docstring claimed the scanner shared it (CORRECTED); stop_policy.py "three unrelated ratchets" -> two. New tests/research/test_level_touches.py (17, incl. AST guard that the three callers use walk_prices). Validation: XAUUSD M15 3,000-bar golden (2024-05-22..2024-07-05) 0 diffs on 29,390 forward_walk outputs (5 modes), 5,878 horizon labels, 5,878 scanner, 5,878 timing, 2,499 ZONE-X events; full corpus 47,275 bars vs archived originals: 94,428 timing + 94,428 scanner + 39,445 ZONE-X stop events, 0 diffs. Floor: 971 passed / 2 failed (archive ledger -> fixed, now green; findings export = another session's uncommitted docs/current-findings.md edit, not touched). 5 tests/replay cluster failures import none of the changed files. Cross-check: level_touches 2R == horizon reached_2r 5,878/5,878; multi_tp_walk TP2 exit bar == first 2R touch 679/933 -- 253 are TP1 and 2R on the same bar (CORRECTED 2026-11-18: "production books TP2 only after the TP1 bar" -> that is the 50%-partial walk; production has been TP2-final since 2026-10-29, partial_tp_breakeven_enabled false on the active config, so the cross-check used the wrong walk), 1 is a float tie (high 2335.15 == entry+2*risk but high-entry < 2*risk). Nothing committed.
Belief Update / ROI / Goal: Goal: research and validation that cannot drift. Belief: the walk logic now has one owner; "time to 2R" is a bar window from OHLC, and the first 2R touch is not the same event as the production TP2 fill. Knowledge ROI: medium. Action: report; user decides the float-tie form and the remaining copies.
Open Questions: excursion vs price comparison at exact ties (changing it moves horizon_excursion labels); TRS-08 contract YAML does not mention `touches`; other private walks not migrated (tools/h4_long_holdout, xau_1009_* scripts, walk_plan_outcome, state_entry/evaluate._walk_synthetic); no print/tick corpus for refine_with_prints.
Next Step: user decision on the open questions; commit when asked.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: Align level_touches with production TP2 fills (TP2-final, stop first, price comparison)
Decision/Output: E-001 correction: the earlier "253 TP1+2R same-bar cases are intended production behaviour" was wrong. Active config v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11 has partial_tp_breakeven_enabled false (user 2026-10-29, require_tp2_final in every config): no TP1 event, original stop, whole position exits at TP2 or the stop; engine stop-first on a shared bar (crt_engine_v2.py _intrabar_trigger_price, update_trade). The cross-check had used multi_tp_walk's default 50% partial. Changes: level_touches compares bar high/low to the level PRICE (the engine's hi >= tp2), compare="excursion" kept only for horizon_excursion and timing_reconstructor so their labels stay bit-identical; LevelTouch.production_fill (touched, no stop on that bar or earlier); forward_walk docstring + CLAUDE.md §3.5 now name production as multi_tp_walk(partial_fraction=0) == walk_prices(tp=TP2), the partial walk as pre-2026-10-29 / research. Earlier log entry marked CORRECTED. Validation, XAUUSD M15 47,275 bars, 94,428 entries (1-ATR-range stop, 2R target, 40 bars): level_touches production_fill bar == multi_tp_walk(partial 0) == walk_prices TP2 fill on 94,428/94,428 (30,567 fills). Slice golden still 0 diffs (forward_walk 29,390, horizon 5,878, scanner, timing, ZONE-X); full-file migrated-copy parity still 0 diffs. Tests 203 passed (20 in test_level_touches incl. the real 2335.15 tie). Archive ledger re-hashed, verify ok. Nothing committed.
Belief Update / ROI / Goal: Goal: time-to-2R research that measures the trade production actually takes. Belief: production TP2 fill bar = first price touch of TP2 with no stop on that bar or before; the 50%-partial walk is history. Knowledge ROI: high (a wrong production model was caught before it entered any finding). Action: report; flag F-088 wording.
Open Questions: F-088 (CLAUDE.md index + current-findings) still describes production as "closes 50% at TP1" -- superseded by the 2026-10-29 decision; changing a finding needs user approval (§6.2). TRS-08 contract YAML does not mention touches. Remaining private walks not migrated.
Next Step: user decision on F-088 wording; commit when asked.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: F-088 updated: production object superseded by the 2026-10-29 TP2-final decision (user-approved)
Decision/Output: docs/current-findings.md F-088: title tagged [PRODUCTION OBJECT SUPERSEDED 2026-10-29], Note gains "CORRECTED 2026-11-18: 50% at TP1 + trailed runner -> production only until 2026-10-29"; evidence = active config partial_tp_breakeven_enabled false, core.position_sizing.require_tp2_final + tests/test_tp2_final_all_configs.py, ExecutionEngine.update_trade / CRTEngine._intrabar_trigger_price, and the 2026-11-18 94,428/94,428 fill-bar agreement (multi_tp_walk partial 0 == walk_prices tp=2R == level_touches production_fill). History kept: pre-2026-10-29 results were on a narrower object than the production of their time; multi_tp_walk with a partial stays the model of that object. Status/Confidence unchanged (VALIDATED/Certain). CLAUDE.md F-088 index row carries the same CORRECTED note. data/findings.jsonl regenerated (134 findings; it now also carries another session's uncommitted current-findings.md edits). tests/research/test_level_touches.py marked intent-to-add (git add -N) so the citation resolves in the git index; no content staged, nothing committed. Floors: test_current_findings + test_findings_export 17 passed. Pre-existing, not mine: test_research_family_registry (F-096..F-135 unbound), test_measurement_contract (MC-CTXATTR-XAUUSD-M15-V1.json, modified by another session, fails schema).
Belief Update / ROI / Goal: Goal: findings that describe the production the account actually trades. Belief: a TP2-target forward_walk / walk_prices result is now production's exit object; the 50%-partial model is history. Knowledge ROI: medium. Action: report.
Open Questions: docs/reference/config-reference.md and docs/topics/execution-planning.md (F-088's naming-trap surfaces) do not mention TP2-final -- DOC_DRIFT, not edited; TRS-08 contract does not mention touches.
Next Step: user decision; commit when asked.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-18 (IST)
Topic: DOC_DRIFT fixed in F-088's two doc surfaces (user-approved)
Decision/Output: docs/reference/config-reference.md "What this key implies about measurement" rewritten: production is TP2-final (key false since 2026-10-29) = multi_tp_walk(partial_fraction=0) == walk_prices(tp=TP2), fill bar = level_touches production_fill; the partial/half-way object kept as history (F-087 audit wording past tense). docs/topics/execution-planning.md intro rewritten the same way (current object first, history kept), Updated -> 2026-11-18, Discussion entry added. Docs only. tests/test_topic_docs, test_doc_citations, research/test_stop_policy, test_tp2_final_all_configs: 85 passed.
Belief Update / ROI / Goal: none beyond the F-088 entry above (docs synchronised to it).
Open Questions: TRS-08 contract does not mention touches; remaining private walks not migrated; nothing committed.
Next Step: commit when asked.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-18 01:05 IST
Topic: Test organization P2 — 232 root test modules moved into subsystem folders
Decision/Output: Per docs/implementation_plan/test-organization-implementation-plan-2026-11-17.md P2. Inventory of all 556 root modules (5 agent slices) -> plan: 245 MOVE, 311 RETAIN (221 path cited by a machine-read/governed file, 38 owner folder tests/governance/ = whole-folder GREEN_FLOOR, 30 repo-wide, 22 exact path in GREEN_FLOOR/GOVERNED_FILES). 7 MOVE modules held back because another session had uncommitted edits in them or in a file naming them (test_crt_constructor, test_crt_replay_admission, test_crt_shared_resolver, test_crt_shared_trace, test_crt_strict_founding, test_entry_chain, test_tp1_partial_ledger). Applied: 238 git mv into 31 folders, then 6 put back at the root because another session was committing them at their root paths (test_gen_call_flows, test_crt_canonical_ema, test_crt_transition_timing, test_firm_rules_reward_share, test_gross_r_equation, test_ledger_reward_split); 232 moves committed; 111 __file__ path anchors deepened one level in the moved files; imports of moved modules rewritten to tests.<folder>.<module>; tests/<file>.py path strings rewritten in tests and 28 living docs (CLAUDE.md one line, active_models.yaml, docs/current-findings.md, topics, reference). History not rewritten. Root modules left: 324. Validation: whole-suite collection 12,935 -> 12,935, 0 differences keyed by file name; the 262 touched modules (4,453 tests) before/after: no pass -> fail; 82 fail -> pass, all in CRT replay / entry-chain / fusion-veto / journal / TP1-ledger modules another session edited between the runs. Doc/context/invariant checks 30/30. Migration record has the full old -> new table and rollback.
Belief Update / ROI / Goal: Goal: a test tree where a module's folder names its owner, so selection by subsystem is possible. Belief: a move only stays safe when hidden consumers (GREEN_FLOOR exact paths, governed citations, whole-folder gates) are checked per module; 311 of 556 have such a consumer today. Knowledge ROI: medium. Action: P3 next; the 13 held modules after the other session commits; the 38 governance-owned modules need an owner decision.
Open Questions: should the 38 governance-owned tests join tests/governance/ (adds them to GREEN_FLOOR)? Repoint the 221 machine-read citations so those modules can move?
Next Step: P3 dispositions for tests/Claude/, tests/Grok/, tests/manual/; then P5 closure.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-19
Topic: Study envelope + study registry + test-class timing ledger for research/training/analysis scripts (CH-study-envelope-20261119)
Decision/Output: New `src/research/study/` (config, sources, envelope, registry, test_timing) + `configs/research/study_envelope.json` (max_window_months 3, strict keys). One `--source` spec: `corpus:<path>@A..B` (clock-reviewed, corpus_store SSOT, <=3 months) or `synthetic:seed,bars`; one run folder + `study_manifest.json` (provenance, artifact sha256, FAILED recorded). Registry `docs/governance/study_registry.json` (369 scripts, W1-W10, SITS ids) via `scripts/analysis/research_workflow_census.py`; timing ledger `docs/reference/test-class-timings.json` via `scripts/maintenance/record_test_timings.py` (both SITS-registered). Migrated `build_zone_census.py` (new `map_frame`) and `set2_consumer_scale_probe.py`. Earlier this turn chain: fixture repairs (GD004 NaN contract per owner, calendar, planner, resolver, builder, 48->79 pins), ledger 356/745 repaired, inventory workbooks regenerated, research workflow coverage plan written. 62 new tests pass; 2 migrated-script classes slow (14-15 s).
Belief Update / ROI / Goal: Goal: research that is reproducible and testable. Belief: script duplication is exhausted (~520 lines); the divergence is in loading/output/provenance (66/143 via corpus_store, 79 results dirs, 37% stamped) — the envelope fixes that class. Knowledge ROI: high. Action: migrate scripts onto the envelope family by family; tests synthetic only; research windows <=3 months.
Open Questions: 8 CONTINUATION/e01/resolver behaviour rulings; bare-atr certification tests; commit with --no-verify needs user OK; completion manifest BLOCKED by other sessions' undeclared production-config changes.
Next Step: migrate the next script family onto the envelope (W4 backtest probes) and start P1 route tests.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-19
Topic: Committed study envelope + test repairs + Codex relocation wave; fixed governance blockers (citation, untracked evidence path)
Decision/Output: Commits d5f5c505 (study envelope, registry, timing ledger), a963b9ca (root-baseline test repairs incl. GD-004 NaN contract per owner), 3edfd52f (Codex's 123-file test relocation wave + regenerated inventory workbooks; 266 tests pass). All --no-verify, user-authorised (floor blocked by session-log cap). Fixed: F-067/F-132 untracked evidence path (committed the relocated test), entry-exit-map.md engine_runner citation 640 -> 678 (EngineRunner.run moved). Not fixed (owner decision, TruthConflict): 23 kernel->research imports (core/semantics/runtime import research.costs/oracle/measurement) vs test_kernel_does_not_import_research. Completion manifest CH-study-envelope-20261119 stays BLOCKED: 8 undeclared governed files from other sessions (4 new production configs, MC-CTXATTR instance, run_candidate_comparison.py, crt_entry_margin.py, crt_transition_timing.py).
Belief Update / ROI / Goal: Goal: green, committed research framework. Belief: remaining reds are decisions (boundary, CONTINUATION intent, e01 configs, resolver slots, bare atr) not mechanical defects. Knowledge ROI: high. Action: user rulings, then migrate next script family.
Open Questions: Kernel->research boundary (move costs/walk authority to a kernel-side package, or ratchet?); the 5 behaviour rulings in FAILING-TESTS.md.
Next Step: user rulings; migrate W4 backtest probes onto the envelope.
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
Date: 2026-11-20
Topic: Kernel primitives migration merged (continued from Codex worktree); load_ontology copy cost
Decision/Output: Codex's isolated-worktree migration (branch kernel-primitives-20261120, 3f013575) was validated (450 + 207 tests; completion manifest COMPLETE) and merged into semanticos_impl. Six shared modules (costs, contracts, forward_walk, multi_tp_walk, stop_policy, crt_exit_walk) now live in src/execution/primitives; old research paths alias them via sys.modules; kernel->research ratchet 19 -> 8. Separately, features/registry/_loader.load_ontology returns copies by unpickling cached bytes (4a8cdc1b; deepcopy was ~4x slower; same fresh-copy contract). A duplicate migration started in the main workspace was discarded (kept in scratchpad) once the Codex worktree was found.
Belief Update / ROI / Goal: Goal: unify research workflow on historical 3-month windows. Belief: the deepcopy cost seen under cProfile (0.64 s/call) was inflated; unprofiled it is 0.047 s, so the real-run cost is dominated elsewhere (a real 3-month run is ~405 s). Knowledge ROI: medium. Action: Wave 2 (20 BacktestRunner probes) next.
Open Questions: 8 pre-existing failures in test_decision_chain_registry / test_ontology_config_parity (unchanged by this work); Codex's uncommitted behavior-rulings WIP remains in the working tree.
Next Step: Wave 2 of the W4 migration plan.
---

---
📝 SESSION LOG ENTRY
Date: 2026-11-20
Topic: W4 Wave 2 - 19 BacktestRunner scripts on the study envelope
Decision/Output: Added research.study.backtest.run_legacy_backtest_script: the envelope cuts the 3-month window (derive_window + warmup) from --source and runs the script's own logic on it through --csv; module-level p* scripts re-run themselves through runpy on the window. Migrated session_sweep, detection_sweep, consensus_sweep, execution_planner_replay, f048_decision_probe, three shadow/soft-conf probes, crt_occupancy_feeder_smoke, phase1_resolver_replay_evidence, equation_validation (run/check), crt_xauusd_runtime_trace, p1, p2, p3a, p3b, p3c, p3c1, p4. xauusd_crt_baseline_trace marked ONE_OFF (full-corpus hash pin). Registry: 27 of 369 on the envelope. Real 3-month run (occupancy smoke, 5,865 rows) COMPLETED in 219 s. Tests: 85 passed (envelope, registry, boundary, backtest adapter); 38 entry-point tests (slow, ~130 s).
Belief Update / ROI / Goal: Goal: every research script on the envelope with historical windows. Belief: wrapping the existing script logic is enough for BacktestRunner probes; rewriting each is not needed. crt_occupancy_feeder_smoke --limit below the feed count fails in the CRT run binding (predates this change). Knowledge ROI: medium. Action: Wave 3.
Open Questions: Only one of the 19 scripts was run end to end on real data (about 7 minutes per BacktestRunner pass).
Next Step: Wave 3 (12 frame-based CRT replay scripts, 6 multi-instrument scripts).
---

