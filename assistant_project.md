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
Date: 2026-12-24T08:00Z
Topic: Stricter FM words for six loose names, two word policies, and agreement and code grounding in the chart check
Decision/Output: CH-strict-fm-words-20261224. Owner: name against definition is one policy, old against new formula is another; fix the words first, re-run the visual review, then measure agreement, then grounding. FM-360 to FM-367 registered (src/research/strict_words.py); the old rows are not edited and name-to-word links are in stricter_than. On 41,500 gold candles of 30 minutes the code equals a second calculation from raw candles with 0 differences. Reported faults before and after: retest on 52.5% (FM-094) to 1.8% (FM-362); equal highs and lows closed through 52.4% and 45.8% to 0; sideways outside the range 45.5% to 0; sweeps under 0.1 ATR 28.4% to 0; re-breaks 25.5% to 0; gaps under 0.1 ATR 20.6% to 0. The visual re-run found that the first FM-365 came back on after a close through the other side (123 of 4,412 candles); fixed. Agreement: 107 of 108 charts read from the picture alone match the code; the miss put a wick on the wrong candle. The 9 reports are 9 of 9 grounded on FMs and on code lines. Nothing in the engine, configuration, G1 or the forward test reads the new words. No profit was read; rules tried stay 4,204.
Belief Update / ROI / Goal: Goal: account D. Belief: words now mean what they say, which makes the next rule readable; it is not evidence of an edge. Knowledge ROI: medium. Action: write new rules only from the standard and strict words.
Open Questions: 16% of FM-361 breaks close less than 0.1 ATR beyond the level; not changed.
Next Step: Owner review of the PR into semanticos_impl.
---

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
Date: 2026-12-23T10:00Z
Topic: ChromaDB, sentence-transformers, LangGraph, MLflow, OpenTelemetry and Ragas made mandatory
Decision/Output: Owner: "we need to make it mandatory No optional". CH-required-frameworks-20261223: the six are base dependencies of tradelatest and tradehlt_research; src/utils/required_frameworks.py names a missing one and stops (called by utils.mlflow_mirror, which the honesty gate imports). tradehlt_research always uses LangGraph, hybrid retrieval, OpenTelemetry and MLflow; h4-week always runs the Ragas and DeepEval checks that need no model. The plain-Python driver and the TF-IDF-only option are gone. Honesty gate and forward-test files not edited, so their hashes hold. Its unittest suite joins the ERP CI job.
Belief Update / ROI / Goal: none (tooling; no effect on account D).
Open Questions: The live path, the lexical search in src/retrieval and the Dockerfile do not use the six.
Next Step: Owner review; save the embedding model once on the PC (tradehlt_research/README.md).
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

---
📝 SESSION LOG ENTRY
Date: 2026-12-23T12:03Z
Topic: Account D pass equation with the daily limit, the time to pass and the 5-trading-day minimum
Decision/Output: CH-account-pass-equation-20261223. src/research/account_pass_equation.py and target_state_equation.md C10.8. Account values come from the account D record; the check runs core.firm_rules.payout_path (firm_legal). 12 cases of 3,000 random accounts at 45, 60 and 90 USD: both phases within 1.3 points, months per phase within 0.4. Adding half an average win to the target distance removed gaps of up to 7 points. For the 30-minute rule's trades (at most 2 a day) the 300 USD limit never binds below about 147 USD risk, and the 5 days add under one trading day even at 90 USD. No config, runtime or firm_rules change.
Belief Update / ROI / Goal: Goal: account D. Belief: with no edge both phases still pass about 1 time in 3, so a pass chance is no evidence for a rule. Knowledge ROI: medium. Action: use the equation for planning risk and time only.
Open Questions: None.
Next Step: Owner review of the PR into semanticos_impl.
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

---
📝 SESSION LOG ENTRY
Date: 2026-12-23T19:27Z
Topic: FM-349 to FM-359 registered for the equation terms that had no id; equation document updated
Decision/Output: Owner asked to update the equation part and register the new words. CH-equation-gap-fm-registration-20261224: 11 decision_chain_formulas entries (H4 bias, midpoint and session gates; CRT, kernel, zone and consensus vote scores; F; direction conflict; variance penalty; final decision). Cards 6, 7 and 9 now cite the registered ids, stale UNREGISTERED labels replaced and 31 drifted citations repointed. Declarations only: no runtime, config or threshold change. docs/analysis/fm-equation-links-2026-12-24.md and .csv link all 47 equation terms to the FM words. Quality momentum reads FM-043/FM-044 (EMA 9/21), not crt_engine ema_fast 2/ema_slow 5. Backtest stop is FM-244 (sweep wick), live stop is FM-166 (current candle). tests/features/test_equation_gap_formulas.py checks each formula against the code.
Belief Update / ROI / Goal: Goal: account D. Belief: the direction-conflict refusal (FM-357) cannot fire on the current EngineRunner, because only the zone payload carries a direction (1 or 0). Edge belief unchanged. Knowledge ROI: medium.
Open Questions: Should FM-357 be made active or retired? tests/test_semantic_grounding.py needs jsonschema, which this PC lacks. pytest is available in TradingEngine/.venv.
Next Step: Owner review; nothing committed.
---
