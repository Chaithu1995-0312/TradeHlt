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
📝 SESSION LOG ENTRY
Date: 2026-12-25T15:55Z
Topic: Buy after a fall on gold tested; count of rules tried raised to 4,334
Decision/Output: Owner's idea: after a particular down time price should go up. 56 locked rules (falling candles in a row, falls of 2 to 4 ATR, buy at each UTC hour) against buying at any time. 0 worth a follow-up. After falls price was higher a day later about as often as after any candle (53.5 in 100).
Belief Update / ROI / Goal: Goal: account D. Belief: a fall alone does not raise the chance of a rise on this file. Knowledge ROI: medium. Action: do not trade a plain dip buy; ask what the owner means by "down time" if not this.
Open Questions: does "particular down time" mean something else.
Next Step: Owner review of the PR into semanticos_impl.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-25T16:00Z
Topic: Crossings of price lines on gold tested; count of rules tried raised to 4,278
Decision/Output: Owner asked to track where price lines cross and see if a pattern appears. Lines through the last two turning highs and lows (30-min and 1-hour, two turn sizes, 4,801 crossings) and the open/close lines were tracked after each crossing against the same points shifted by whole weeks. 0 of 28 measurements stand out, 0 of 32 trading rules pass. Plan locked first. The count also takes in 41 changes to the frozen gold rule run earlier the same day.
Belief Update / ROI / Goal: Goal: account D. Belief: a crossing of price lines tells nothing about gold's next move. Knowledge ROI: low. Action: none on trading; do not re-tune crossings on this file.
Open Questions: none.
Next Step: Owner review of the PR into semanticos_impl.
---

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
Date: 2026-12-25T06:35Z
Topic: How much of the 36 English rules comes from the codebase, checked directly and scored with Ragas and DeepEval
Decision/Output: 22 of 36 rules have their logic in code; 14 were composed in this project from registered words. 161 of 163 numbers in the code rules trace to a file and line (the other 2 are E2's stop and target). Ragas faithfulness (qwen2.5:14b on Kaggle): code rules 0.63, composed 0.01, wrong-code control 0.14. DeepEval 0.35, 0.41, 0.08: not reliable here. No repo code changed; HtmlArtifacts/english_rules_20261225.html updated.
Belief Update / ROI / Goal: Goal: account D, indirectly. Belief: the direct check is the measure; Ragas is a usable second opinion for this, DeepEval with this judge is not. Knowledge ROI: medium. Action: none on trading.
Open Questions: none.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-24T20:20Z
Topic: Trading rules written in English that run, built on one year of gold and checked once on the next
Decision/Output: CH-english-rules-20261225. Owner asked for English as code, improved on one year and tested on another. src/research/rule_language.py reads fixed sentence shapes and refuses unclear ones with a line number; rule_words.yaml ties each word to an FM row; rules_in_english.txt holds the 36 rules. Learning year 2024-11-21 to 2025-11-20, then a lock, then one run on 2025-11-21 to 2026-11-20: 36 of 36 rules give the same signals, sides, stops and targets as their code (36,501 signals). Grammar: docs/research/english-rules.md. Tests: tests/research/test_rule_language.py (51). Status page: HtmlArtifacts/english_rules_20261225.html.
Belief Update / ROI / Goal: Goal: account D, indirectly. Belief: a rule's text can now be the code, so a rule cannot be tested wrongly because of its wording (N8 was). It says nothing about profit; no profit was read and rules tried stay 4,205. Knowledge ROI: medium. Action: write new rules in this language first.
Open Questions: none.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-24T19:50Z
Topic: Planned risk of the frozen gold rule's paper test raised from 45 to 60 USD
Decision/Output: CH-asian-continuation-risk-60-20261225. Owner chose 60 USD. With 2026 stops and lots rounded down it really risks about 43 USD a trade (45 gave about 27). Registration section 9, counting starts 2026-12-26 UTC, lock renewed; no trade had been counted. Rule, costs, looks and bounds unchanged.
Belief Update / ROI / Goal: Goal: account D. Belief: size changes the time to pass, not the edge; the verdict in R does not depend on it. Knowledge ROI: low.
Open Questions: none.
Next Step: Owner review of the PR into semanticos_impl.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-24T19:40Z
Topic: One stricter version of the frozen 30-minute gold rule tried once; count of rules tried raised to 4,205
Decision/Output: Owner asked to improve the gold rule with the parts already built. G2 = the frozen rule, but the signal candle must close at least 0.1 ATR beyond yesterday's high or low (the active config's noise limit) and only the first such signal per server day and direction counts. Locked before scoring, run once. Same test folds: G2 +0.350R over 213 trades, frozen rule +0.328R over 236, difference +0.022R (95% -0.048 to +0.092), so not clearly better. Gate: IN_SAMPLE, Deflated Sharpe 0.42. The run typed 4,214 because the local review log counted the nine rules of 2026-12-24 again; the true count is 4,205.
Belief Update / ROI / Goal: Goal: account D. Belief: the frozen rule stays; its signal cannot be improved provably on the file it came from. Knowledge ROI: low. Action: none on trading; do not re-tune G2.
Open Questions: none; the planned risk is settled in the entry above.
Next Step: Owner review of the PR into semanticos_impl.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-24T08:30Z
Topic: FM registry line numbers corrected; test ties the frozen gold rule's own code to the registered FMs
Decision/Output: CH-registry-lines-gold-parity-20261224. All 349 FMs were traced to a function, file and line. 71 registry rows named the right code at an old line (63 FM rows, SP-014 and 7 inventory rows); only the line text changed and every recorded code hash still matches. The gold rule computes its own ATR and yesterday's high and low; on real gold they equal FM-074, FM-149 and FM-150 on all 293 entries. tests/research/test_gold_rule_matches_registry.py now fails if they differ. The frozen rule is not edited.
Belief Update / ROI / Goal: Goal: account D. Belief: the gold rule means what its FM words say. Knowledge ROI: low, it removes a risk. Action: none on trading.
Open Questions: the Retest inventory row records an older hash of its function, so its line was left alone; the function changed after the row was reviewed.
Next Step: Owner review of the PR into semanticos_impl.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-24T08:00Z
Topic: Stricter FM words for six loose names, two word policies, and agreement and code grounding in the chart check
Decision/Output: CH-strict-fm-words-20261224. Owner: name against definition is one policy, old against new formula is another; fix the words first, re-run the visual review, then measure agreement, then grounding. FM-360 to FM-367 registered (src/research/strict_words.py); the old rows are not edited and name-to-word links are in stricter_than. On 41,500 gold candles of 30 minutes the code equals a second calculation from raw candles with 0 differences. Reported faults before and after: retest on 52.5% (FM-094) to 1.8% (FM-362); equal highs and lows closed through 52.4% and 45.8% to 0; sideways outside the range 45.5% to 0; sweeps under 0.1 ATR 28.4% to 0; re-breaks 25.5% to 0; gaps under 0.1 ATR 20.6% to 0. The visual re-run found that the first FM-365 came back on after a close through the other side (123 of 4,412 candles); fixed. Agreement: 107 of 108 charts read from the picture alone match the code; the miss put a wick on the wrong candle. The 9 reports are 9 of 9 grounded on FMs and on code lines. Nothing in the engine, configuration, G1 or the forward test reads the new words. No profit was read; rules tried stay 4,204.
Belief Update / ROI / Goal: Goal: account D. Belief: words now mean what they say, which makes the next rule readable; it is not evidence of an edge. Knowledge ROI: medium. Action: write new rules only from the standard and strict words.
Open Questions: 16% of FM-361 breaks close less than 0.1 ATR beyond the level; not changed.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-24T07:00Z
Topic: Chart check: exact FM lookup for reports from a chart reader, and a first read of 84 gold charts
Decision/Output: CH-chart-check-20261224. tradehlt_research/chart_check.py and the chart-check command. All 341 FMs are looked up; a wrong id or quote rejects the report; Ragas and DeepEval score the rest. Claude read 84 charts of FM-090 to 094, 252 to 261, 304, 305, 308, 309, 313 and 314 on 30-minute gold. A second calculation agrees with the FM table on every candle except exact price ties and rounding (at most 26 of 41,900 per word), so the code follows its text. Nine suspicions about meaning passed the lookup. Counts on all candles: FM-094 is on for 52% of candles and measures the fast EMA, not the swept level; 26% of FM-308 breaks are of a level already closed beyond; 46% of FM-314 candles have already closed outside the range; 52% of equal highs (FM-258) and 46% of equal lows (FM-259) were already closed through; 21% of active gaps (FM-253) are thinner than 0.1 ATR; FM-256 has the opposite sign in the text. No profit was read, so the count of rules tried does not change. No formula, config or runtime change.
Belief Update / ROI / Goal: Goal: account D. Belief: the FM code is right but several words mean less than their names say. Knowledge ROI: medium. Action: settle the meanings before writing new rules from them.
Open Questions: Which meanings should change? Each would need a new FM id.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-24T05:00Z
Topic: 9 more written rules run once through the honesty gate; count of rules tried raised to 4,204
Decision/Output: Owner chose "Run all 9 once". N8 with its buy side corrected (the first test read FM-256 and FM-258 with the wrong sign for buys) and S1b, S3b, S10b, N1b, N3b, N6b, N7b, N9b (the same rules with the older formula of some words), locked before scoring, 30-minute gold, May 2023 to November 2026. Gate NESTED FAIL: +0.140R over 377 trades, interval +0.001 to +0.276, t-test p 0.066, Deflated Sharpe 0.03. Four of five folds picked N1b, which is almost the frozen rule itself. Corrected N8 loses 0.17R a trade. With a bound for all 36 rules, none is above 0. CH-rule-count-9-20261224 lists the run by evidence hash.
Belief Update / ROI / Goal: FM-256 and FM-258 are positive when the level is above price, FM-330 is negative. Action: none on trading; do not re-tune these rules.
Open Questions: none.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T20:32Z
Topic: 27 written rules run once through the honesty gate; count of rules tried raised to 4,195
Decision/Output: Owner chose "Run all 27 once". Rules S1 to S17 (own code and active settings) and N1 to N9, E2 (FM words), locked before scoring, 30-minute gold, May 2023 to November 2026. Gate NESTED FAIL: +0.046R over 149 trades, interval -0.200 to +0.309. Alone, 26 of 27 lose after costs, 20 clearly. Best is N1 (+0.35R, 89 trades, bound for 27 rules -0.12R), a subset of the frozen rule on the candles it was picked on. S16 and S17 ran with fixed 3R and 2R targets. CH-rule-count-27-20261224 lists the run by evidence hash.
Belief Update / ROI / Goal: none of the 27 rules shows an edge on this file. Action: none on trading; do not re-tune them.
Open Questions: none.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T20:30Z
Topic: Lot size step (FM-249) in the account D pass equation
Decision/Output: CH-lot-size-equation-20261224: src/research/lot_size_equation.py turns the trade profile into its real-lot values (lots rounded down to 0.01, no trade below that) before account_pass_equation.phase. With 2026 stop sizes at $45 planned risk, 72 of 86 signals open and a signal risks $27.5 on average; both phases take 1.7 to 2.1 times as long. 12 cases agree with the payout_path replay within 5 points. Locked forward-test files untouched.
Belief Update / ROI / Goal: none (planning; not evidence of an edge). Action: none on trading.
Open Questions: the broker's smallest lot and lot step are configured, not measured.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T19:27Z
Topic: FM-349 to FM-359 registered for the equation terms that had no id; equation document updated
Decision/Output: Owner asked to update the equation part and register the new words. CH-equation-gap-fm-registration-20261224: 11 decision_chain_formulas entries (H4 bias, midpoint and session gates; CRT, kernel, zone and consensus vote scores; F; direction conflict; variance penalty; final decision). Cards 6, 7 and 9 now cite the registered ids, stale UNREGISTERED labels replaced and 31 drifted citations repointed. Declarations only: no runtime, config or threshold change. docs/analysis/fm-equation-links-2026-12-24.md and .csv link all 47 equation terms to the FM words. Quality momentum reads FM-043/FM-044 (EMA 9/21), not crt_engine ema_fast 2/ema_slow 5. Backtest stop is FM-244 (sweep wick), live stop is FM-166 (current candle). tests/features/test_equation_gap_formulas.py checks each formula against the code.
Belief Update / ROI / Goal: Goal: account D. Belief: the direction-conflict refusal (FM-357) cannot fire on the current EngineRunner, because only the zone payload carries a direction (1 or 0). Edge belief unchanged. Knowledge ROI: medium.
Open Questions: Should FM-357 be made active or retired? tests/test_semantic_grounding.py needs jsonschema, which this PC lacks. pytest is available in TradingEngine/.venv.
Next Step: Owner review; nothing committed.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T18:42Z
Topic: FM ids for the parts of the 30-minute gold and account D equation that had none
Decision/Output: Owner: "update the equation part and register fm id of the new invented words". CH-equation-fm-words-20261224: FM-340 same_direction_run, 341 prior_day_breakout_signal (S), 342 swap_nights_held, 343 booked_trade_cost (k), 344 booked_net_r (R), 345 mean_net_r (m), 346 account_phase_pass_chance (P), 347 account_phase_trades (N), 348 account_phase_months. Producers: src/research/equation_words.py (new) and research.account_pass_equation (unchanged). On the gold file the words give the locked rule's S on all 37,695 candles and the same R on 292 closed trades. Locked forward-test files untouched. Equation: docs/research/equation-in-fm-words.md.
Belief Update / ROI / Goal: none (naming; not evidence of an edge). Action: none on trading.
Open Questions: none.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T17:55Z
Topic: Rules tried on gold raised from 3,895 to 4,168 after the FM tests
Decision/Output: CH-rule-count-fm-20261223. Owner asked to use the FM list to improve the 30-minute equation. Plan written first, 67 FM values, all three tests failed: best single FM as a filter -0.132R and all FMs by ridge -0.065R against keeping all 195 later trades; an FM model on every 30-minute candle +0.009R over 476 trades (95% -0.116 to +0.135). The equation is unchanged. configs/research/rules_tried.json now starts gold at 4,168 (268 + 1 + 4 more) and lists the run by hash.
Belief Update / ROI / Goal: Goal: account D. Belief: FM values do not pick better trades by more than about 0.3R as filters or 0.2R as a signal. Knowledge ROI: medium (closes the FM route on this file). Action: none on the rule.
Open Questions: smaller effects could not be seen.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T12:30Z
Topic: Honesty gate counts the rules tried instead of trusting a typed number
Decision/Output: Owner: "continue next step". CH-rule-count-20261223: a run's rules are counted in the review log before any is scored; rules_tried_total must equal that count or the run stops. The log is the record, MLflow a copy. configs/research/rules_tried.json holds the starting number per set of candles (gold 3,895, CRT studies and other gold tests not included) and the nine gate runs it covers. An unlisted candle file is refused; a run made elsewhere with too low a total is recorded as FAIL. The --no-mlflow switch is gone (owner: no optional frameworks). Forward-test files untouched. Tests: tests/research/test_rule_count.py.
Belief Update / ROI / Goal: Goal: account D. Belief unchanged: no evidence of an edge. Knowledge ROI: low (plumbing), but a miscount can no longer pass a rule. Action: none on the rule.
Open Questions: the log is per checkout (results/ is not in git).
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T12:03Z
Topic: Account D pass equation with the daily limit, the time to pass and the 5-trading-day minimum
Decision/Output: CH-account-pass-equation-20261223. src/research/account_pass_equation.py and target_state_equation.md C10.8. Account values come from the account D record; the check runs core.firm_rules.payout_path (firm_legal). 12 cases of 3,000 random accounts at 45, 60 and 90 USD: both phases within 1.3 points, months per phase within 0.4. Adding half an average win to the target distance removed gaps of up to 7 points. For the 30-minute rule's trades (at most 2 a day) the 300 USD limit never binds below about 147 USD risk, and the 5 days add under one trading day even at 90 USD. No config, runtime or firm_rules change.
Belief Update / ROI / Goal: Goal: account D. Belief: with no edge both phases still pass about 1 time in 3, so a pass chance is no evidence for a rule. Knowledge ROI: medium. Action: use the equation for planning risk and time only.
Open Questions: None.
Next Step: Owner review of the PR into semanticos_impl.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T10:00Z
Topic: ChromaDB, sentence-transformers, LangGraph, MLflow, OpenTelemetry and Ragas made mandatory
Decision/Output: Owner: "we need to make it mandatory No optional". CH-required-frameworks-20261223: the six are base dependencies of tradelatest and tradehlt_research; src/utils/required_frameworks.py names a missing one and stops (called by utils.mlflow_mirror, which the honesty gate imports). tradehlt_research always uses LangGraph, hybrid retrieval, OpenTelemetry and MLflow; h4-week always runs the Ragas and DeepEval checks that need no model. The plain-Python driver and the TF-IDF-only option are gone. Honesty gate and forward-test files not edited, so their hashes hold. Its unittest suite joins the ERP CI job.
Belief Update / ROI / Goal: none (tooling; no effect on account D).
Open Questions: The live path, the lexical search in src/retrieval and the Dockerfile do not use the six.
Next Step: Owner review; save the embedding model once on the PC (tradehlt_research/README.md).
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T10:00Z
Topic: Checkout shrunk from about 1.5 GB to 0.7 GB with no loss of information
Decision/Output: CH-data-file-shrink-20261223. The 24 docs/analysis/llm_lookup_* .jsonl files (706 MB) are tracked as .jsonl.gz (100 MB); docs/analysis/llm_lookup_packed_files.json lists the original hashes, all 24 already pinned by the packets' manifests, and scripts/maintenance/unpack_lookup_data.py (SCR-551) restores and verifies them. Removed 4 models/*/*/rr_dataset.json files byte-identical to the rr_dataset_202605_v1.json beside them; train_rr_model.py already falls back to that name. No trading code, config or active model changed.
Belief Update / ROI / Goal: Goal: smaller codebase. Belief: the size is data, not code; identical functions in src, scripts and tests are only about 1,800 lines. Knowledge ROI: low (maintenance). Action: none on trading.
Open Questions: Merge the repeated functions? What to do with archive/? Both left alone.
Next Step: Owner review; merging also authorizes removing the 4 tracked models/ files (GITIGNORE_SCHEMA.md section 3).
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T08:40Z
Topic: Honesty gate linked to the existing review log, review step and research agent
Decision/Output: Owner asked to reuse what is built. CH-honesty-gate-review-link-20261223: every gate run adds one line to the hash-chained log of tradehlt_research (gate-record; the gate's run command does it itself); review --evidence judges the file again, stores the verdict with the decision and refuses to admit unless PASS, with the hold-out check unchanged; the research agent gets read_gate_verdicts and no way to start a backtest. governance.measurement_result_log was checked and not used: its lines say a contract sealed beforehand was executed, and gate runs have none. The evidence of the two gold runs is kept in docs/research/honesty-gate/runs/ as separate files. Forward-test files untouched. Tests: tests/research/test_gate_review_link.py (9), added to the ERP CI job.
Belief Update / ROI / Goal: Goal: account D. Belief unchanged: no evidence of an edge from this file. Knowledge ROI: low (plumbing), but failed runs are now remembered. Action: none on the rule.
Open Questions: none.
Next Step: Owner review; then gate-record for the two gold runs on the PC, since results/ is not in git.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T04:30Z
Topic: Honesty gate (PR 20): owner review reconciled
Decision/Output: Rule counts traced by re-running the original search: 3,857 rules with 300+ signals (same names as the gate's family), 3,844 of them scored, plus 10 filters = 3,854. The gate's repeated search declares 3,867 (3,857 + 10). Deflated Sharpe 0.20 is all 292 trades on realistic fills; 0.42 is the 236 test-fold trades from May 2024 (all 292 in the harness: 0.22). Interval labelled two-sided backtest interval; FORWARD results warn that a pre-registered test is decided by its own terms. New test: a trade from the last training candle held to the limit ends one candle before the test fold, so the gap stays one holding period. CI installs the honesty_gate extra, so the MLflow tests run. Table: docs/research/honesty-gate/README.md.
Belief Update / ROI / Goal: Goal: account D. Belief unchanged: no evidence of an edge from this file. Knowledge ROI: medium (a consistent record for the forward test). Action: none on the rule.
Open Questions: none.
Next Step: Owner merges PR 19, then PR 20.
---
📝 SESSION LOG ENTRY
Date: 2026-12-23T04:17Z
Topic: Forward-test registration reconciled with the owner's review of PRs 19 and 20, dated notes added and lock renewed
Decision/Output: CH-asian-continuation-forward-prereg-notes-20261223. PREREGISTRATION.md section 8: 3,857 rules generated, 3,844 traded, 3,854 with the 10 later filters (Deflated Sharpe 0.20 with each); 0.20 is the original search, 0.42 the walk-forward harness on 236 trades. The verdict uses only mean - z x sd / sqrt(n); the honesty gate's week-bootstrap interval never decides it. Drawing whole weeks gives a 4.1% false-pass rate against 4.3% by single trades, so the z values stay. Counting starts 2026-12-24 so nothing counted predates the notes. Rule, costs, looks and bounds unchanged.
Belief Update / ROI / Goal: Goal: account D. Belief: the repeated search made +0.024 R in a walk-forward, so +0.239 R is optimistic; at +0.024 R the test passes 7% of the time. A result other than SUPPORTED is the likeliest and would not prove zero. Knowledge ROI: high, slow. Action: run the frozen rule forward, no tuning.
Open Questions: The runner has not run on a real MT5 terminal.
Next Step: Owner merges PR 19, then PR 20 (keep both entries where they conflict in this file and system_flow_atlas.html).
---
📝 SESSION LOG ENTRY
Date: 2026-12-22T18:30Z
Topic: Backtest honesty gate: typed backtest inputs, a walk-forward harness and one admission check
Decision/Output: Owner asked for the BacktestInput/CostModel/PositionSizing Pydantic modules and a harness joining TimeSeriesSplit, scipy.stats.bootstrap, MLflow and OpenTelemetry. CH-honesty-gate-20261222: src/research/honesty_gate/ (contracts, engine, significance, walk_forward, gate, telemetry, CLI), configs/research/honesty_gate_policy.json, docs/research/honesty-gate/README.md, extra tradelatest[honesty_gate], test added to the ERP CI job, M30 added to research.resample. Reuses walk_prices, ComponentCostModel, rollover_weekdays and CandleLoader. The frozen 30-minute rule, its paper runner and its forward test are untouched. Tests: tests/research/test_honesty_gate.py (46). Status page: HtmlArtifacts/honesty_gate_20261222.html.
Belief Update / ROI / Goal: Goal: account D. Belief: on XAUUSD M30 the fixed rule's folds give +0.328 R with an interval above 0, yet repeating the 3,857-rule search inside each training window gives +0.024 R (interval -0.115 to +0.160). A positive interval on folds of an already chosen rule is therefore not evidence, and the gate labels it IN_SAMPLE. Knowledge ROI: high. Action: send new ideas through the gate as families; judge the frozen rule only by its forward test.
Open Questions: Should short_break_retest and other existing studies be re-run through the gate?
Next Step: Owner review of the PR into semanticos_impl.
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

---
📝 SESSION LOG ENTRY
Date: 2026-12-24 15:40 IST
Topic: Equal highs/lows judged once, at formation (FM-368, FM-369)
Decision/Output: Owner: "Goal is to align as per market". FM-363/364 judged equality with the current ATR, so a pair could become equal days later. New rows FM-368/369 judge it at the later swing; FM-363/364 unchanged. Engine and configs untouched; no profit read.
Open Questions: whether 0.1 ATR is the right tolerance for "equal" (owner to judge on charts).
Next Step: owner review of the PR.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-24 15:45 IST
Topic: PR 33 CI fix and task artifact
Decision/Output: green-floor failed on FM-368/369 ast_sha256: hashed with Python 3.13, CI uses 3.12. Recomputed with 3.12. The earlier PR text saying the floor already failed on the base was wrong (true only on 3.13). Added HtmlArtifacts/equal_levels_20261224.html and its atlas entry.
Belief Update / ROI / Goal: Goal: words that mean what they say. Belief: registry hashes must be taken with the CI Python. Knowledge ROI: medium. Action: use 3.12 for registry rows.
Open Questions: tolerance for "equal" (owner).
Next Step: owner review of PR 33.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-25 15:00 IST
Topic: Account D as criteria for the 36 English rules
Decision/Output: Owner: "link account d rules as a criteria to rules", risk "up to 60$, not fixed", trading days "x which we need to find". CH-account-rule-criteria-20261225: src/research/account_rule_check.py, account_rule_criteria.json, rule_results.json (recorded results tied to each rule's wording), docs/research/account-rule-criteria.md. Accepted none; not proven G1, N1, N1b, S3b; rejected 32 for losing money after costs. Tests: 14.
Belief Update / ROI / Goal: Goal: account D. Belief: the account limits and the 5-day minimum reject nothing at up to $60; the missing part is a proven edge. Knowledge ROI: medium. Action: G1 waits for its forward test.
Open Questions: none.
Next Step: owner review of PR 35.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-25T11:00Z
Topic: Account D numbers review; firm_legal min_risk only binds a sized-down trade
Decision/Output: Checked account D numbers. Record matches FundedNext (8%/5% targets $480/$300, daily $300, max $600 static, 5 days, no time limit, fee $59.99; help 17255124 dated 2026-10-02). G1 at a $60 cap: equation 70% / 34% (no edge), replay of 1,000 accounts 70% / 31%; 13.9 vs 13.3 months; 85 trading days ~ 14 months is right (about 6 trade days a month). $40 cap: the firm_legal replay took no trades because min_risk_usd $30 applied to every trade and real risk is about $28.4. Fixed: smallest risk = min(min_risk_usd, stop budget). Replay after: $40 84% / 28.1 months, $45 80% / 22.4 months (+0.12R). Manifest CH-firm-legal-min-risk-near-floor-20261225.
Belief Update / ROI / Goal: Goal: account D plan numbers people can trust. Belief: the pass equation agrees with the replay within 3 points at $28-$47 risk; the earlier $40 figure was right by luck of the formula, now replay-backed. Knowledge ROI: medium. Action: none beyond review.
Open Questions: min_risk_usd 30 ASSUMED. Pass chances are planning, not evidence for G1.
Next Step: Owner review of the PR.
---


---
📝 SESSION LOG ENTRY
Date: 2026-12-25 16:00 IST
Topic: Newer FM words for new English rules, and English rules in the honesty gate
Decision/Output: Owner: "Yes and fix the gaps and inconsistencies". CH-english-words-gate-20261225: a new rule that uses an older word is refused and told the standard one (11 words); N6, N7, S1b, S3b, S10b, N7b, N9b keep theirs to repeat past results. Added FM-304, 305, 360, 361, 362, 365, 366 as words. src/research/english_family.py and `english:RULE` run a rule in the gate as written; the gate accepts price targets. Found: S16 and S17 were counted with a fixed target, not their text, so account D now says NOT_TESTED for them instead of REJECTED. No rule was scored; rules tried stay 4,205.
Belief Update / ROI / Goal: Goal: account D. Belief: a rule's record is only about its text if the run traded that text. Knowledge ROI: medium. Action: score S16 and S17 as written only if the owner wants to spend two tries.
Open Questions: whether to test S16 and S17 as written.
Next Step: owner review of the PR.
---

---
📝 SESSION LOG ENTRY
Date: 2026-12-25 16:05 IST
Topic: Zone check on, and one stated 0.60 score bar (active config version)
Decision/Output: Owner approved both. CH-zone-check-and-score-bar-20261225: new version v2_htfcrt_throughput_tau60_sess59_wick_firm_balance_zonecheck_2026_12, ACTIVE_VERSION moved to it, params and hash unchanged, no source change. backtest.bypass_zone_invalid=false; decision_engine.score_threshold, threshold_min and threshold_max = 0.60. XAUUSD M15, 84,390 candles: same 32 trades and 49 decisions; 10 refusals renamed weak_setup to low_score; 0 invalid zones. With zones forced invalid on 5,999 candles: 5 trades before, 0 after. Round-one research tests now name the version they are sealed to.
Belief Update / ROI / Goal: Goal: account D, settings that say what the engine does. Belief: the zone bypass never mattered on this file but would have skipped the score bar on the paper rail. Knowledge ROI: medium. Action: read the bar as 0.60 everywhere.
Open Questions: tests/test_reachability_golden.py was already stale (golden is from v2_htfcrt_2026_08).
Next Step: owner review of the PR.
---
