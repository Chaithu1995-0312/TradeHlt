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
Date: 2026-11-28 IST
Topic: Validation of ideas #236–#255 (scratch, read-only, training windows only); task page RV-216-255 updated
Decision/Output: Re-walked CRT and random pools (1,458 each, exact reproduction) under 3 tie rules, later-signal rules, 5 stop lengths, edge curve and stage split. Random's loss = its shorts (−0.147R), not the walker; wider stop at fixed $ risk payout 0.166/0.185 vs 0.095, mostly lower cost per R. 5 refuted or reversed, 1 null (#240), 1 lead (#241), 13 done, consistent, adopted, partly true, reframed or not applicable. Page, atlas card and findings note updated.
Belief Update / ROI / Goal: Goal: account-D payout. Belief: the random baseline is a short-side drift artifact; a wider stop is the first lever that moves payout, but mostly through cost, not edge. Knowledge ROI: high. Action: stop testing tie rules and signal-order rules; the next test is a stop-width rule pre-registered against its own no-edge twin, plus a stop-matched random twin.
Open Questions: Pre-register ×1.5 / ×2 stop (fixed $ risk) for a rotation null? Build a stop-matched random twin? Holdout still sealed; cost fix still uncommitted.
Next Step: Owner's choice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-28 IST
Topic: Validation of ideas #256–#275 (scratch, read-only, training windows only); task page RV-216-275 updated
Decision/Output: Resolved 8 of 19 tie trades with M5/M15 (stop-first right 5 of 6). Re-walked both pools with a next-bar-open fill (no change: CRT kept +0.049R, gap +0.075R H1-only). CRT vs every-bar twins matched on signal-bar shape, direction, session block and CRT's own stop: +0.101 ± 0.048R pool, +0.119 ± 0.056R kept (≈2 errors, not pre-registered; twins −0.02/−0.07R). Phase-1 TIMEOUT split: 0.535 stuck ~$460 down by admission `firm_max_loss_room` with the user-side $90 max_loss_buffer_usd, 0.012 period stand-in, 0 data-end — corrects the #245 row and the findings note at source. Holdout (~122 trades) detects ≥0.31R one-sided only. 10 refuted/reversed/no, 1 null, 9 done/supported/partly/adopted. Scratch ideas256_*.py.
Belief Update / ROI / Goal: Goal: account-D payout. Belief: phase-1 failure is mostly the account freezing near the floor under the user's own one-stop buffer, not time; CRT has a relative edge over matched entries (~2 se) but no absolute edge yet. Knowledge ROI: high. Action: stop testing fills, tie rules and signal order; owner to decide on the buffer/sizing-near-floor question and on pre-registering the stop-width + matched-twin test.
Open Questions: Keep max_loss_buffer_usd 90, or model smaller size near the floor? Pre-register ×1.5/×2 stop + twin test? Holdout sealed; cost fix uncommitted.
Next Step: Owner's choice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-28 IST
Topic: Renamed task page file to match its #216–#275 scope
Decision/Output: HtmlArtifacts/rules_216_235_validation_20261127.html moved (not deleted) to HtmlArtifacts/rules_216_275_validation_20261127.html; links updated in system_flow_atlas.html and docs/current-findings.md; artifact republished at the same URL (v4). Older log entries keep the old name as history.
Belief Update / ROI / Goal: none (mechanics)
Open Questions: near-floor sizing vs $90 margin; pre-register stop + matched-entry test; cost fix uncommitted; holdout sealed.
Next Step: Owner's choice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-28 IST
Topic: Account D drops C's $90 max-loss margin (owner: "No more dual contracts go with account d")
Decision/Output: accounts.D.firm_rules.max_loss_buffer_usd 90 -> 0 in the active config (capital_management, outside params, hash-neutral) and in configs/research/accounts/account_d_stellar_2step_6k.json; C keeps 90. target_state_equation.md C8d.2 + Card 10 corrected (D floor $5,490, freeze after a $510 fall); target page rebuilt; findings note, task page v5, atlas card, memory updated. 64 account/firm tests pass. CRT kept book: phase 1 pass 0.419 -> 0.453, max-loss breach 0 -> 0.030, funded 0.198 -> 0.235, any breach 0.061 -> 0.131, paid 0.095 -> 0.128; random paid 0.005 -> 0.008.
Belief Update / ROI / Goal: Goal: account-D payout. Belief: the margin was costing about a third of the payout chance, at the price of twice the breaches; trade edge unchanged. Knowledge ROI: medium. Action: D is judged on its own firm rules only.
Open Questions: Are the other C-copied D limits (4.5% day cap $270 vs firm $300, $90 stop, 1.5% open risk, 0.15 min net) also to go? Nothing committed.
Next Step: Owner's choice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-28 IST
Topic: FundedNext programs registered as individual research accounts (owner: "One per program: E at 6K, F at 5K, plus the Instant code change for G later")
Decision/Output: New configs/research/accounts/account_e_stellar_1step_6k.json (target $600, daily $180, max $360, 2 days, 7-day cycles) and account_f_stellar_lite_5k.json ($400/$200, daily $200, max $400, 2 days/phase, 14-day cycles), firm rules only (buffer 0, EAs true), values from the FundedNext knowledge base + plan catalog read 2026-11-28. D, E, F load through FirmRules.from_account + PayoutRules.from_account_record. Task page v6, findings note, atlas card, memory updated. Active config untouched.
Belief Update / ROI / Goal: Goal: compare FundedNext deals on their own contracts. Belief: E and F have tighter loss limits than D at similar size. Knowledge ROI: medium. Action: G waits for a FirmRules version (trailing max loss, optional daily limit and target).
Open Questions: Lite 5K catalog 3%/4% vs help centre 4%/8%; 15% challenge-phase reward (1-Step/2-Step) not modelled and D's record says none; $20 min / 3.5% fee not re-read per program; no payout run for E/F. Nothing committed.
Next Step: Owner's choice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-28 IST
Topic: Payout run for account E (Stellar 1-Step 6K) vs D (owner: "Payout run for E Stellar 1")
Decision/Output: scratch account_e_payout.py / _stop54.py. CRT: E at $90 stop daily-breaches 0.861, paid 0.023; E at $54 stop passes 0.300, any breach 0.156, paid 0.204, mean $69/world; D at $90 passes 0.241, breach 0.136, paid 0.127, mean $86. Random on E $54 paid 0.014. Task page v7, findings note.
Belief Update / ROI / Goal: Goal: pick the FundedNext deal with the best payout odds. Belief: E needs a smaller stop; sized to its limits it pays more often than D, but smaller amounts, still on a book with no proven edge. Knowledge ROI: medium. Action: compare per-fee value before choosing.
Open Questions: 15% challenge reward and "enough growth" not modelled; lot rounding at $54; F not run. Nothing committed.
Next Step: Owner's choice.
---
📝 SESSION LOG ENTRY
Date: 2026-11-28 IST
Topic: Pick the FundedNext account with the best payout per fee (D, E, F at matched stops)
Decision/Output: Payout per fee dollar F 1.73, D 1.43, E 1.05 (CRT book, training only). Random trades paid 0.008-0.014 and lost most of the fee on all three. Scratch account_def_payout.log; page section account-pick.
Belief Update / ROI / Goal: Goal: choose an account the system can pass and get paid on. Belief: account choice moves value ~1.6x but cannot rescue a book with no proven edge. Knowledge ROI: medium. Action: confirm F's real limits before picking.
Open Questions: F limits (plan list vs help centre); fee refund and 15% challenge reward not modelled.
Next Step: Owner picks an account or asks for F's limits to be re-checked.
---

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
Date: 2026-11-29 IST
Topic: Decision-chain registry reviewed and re-pinned (owner: "Review and re-pin all"); governance floor green apart from staging
Decision/Output: Reviewed the 4 changed producer functions. crt_engine_v2 score_retest / compute_soft_confirmation (uncommitted, CH-crt-shared-geometry-step1): the three band lines moved into retest_geometry.retest_depth_band; same math (Range.size == h_ref - l_ref; ATR > 0 already enforced in both callers). execution_planner._derive_intent: docstring only (code AST equal ignoring the docstring). backtest_v2 TradeJournal.on_trade_closed: reviewed-execution branch (SEM-042, 09b1ce04) + reconciliation tax-rate fix (2b87986f); FM-154 journal_net_r observed_behaviour extended with the reviewed branch (denominator execution.ordinary_loss, commission + signed swap) and the uncommitted gap-stop fill-at-open rule. 92 pins re-pinned (87 producer hashes + 5 source-surface hashes) by scratch repin.py; validate_decision_chain_registry() = 0 errors. Script matrix regenerated. Floor --all: 3 failed / 988 passed before the matrix rebuild; the 2 matrix tests now pass; only test_findings_evidence_paths_resolve remains (clears when the cited files are staged).
Belief Update / ROI / Goal: Goal: commit F-142..F-147 with code. Belief: the research cost-rule code (walk.py, stack_walk.py, stack_pooled.py, stack_search.py) is interleaved with session 0135e636's uncommitted swap / audit-fix hunks and calls its market_calendar.rollover_weekdays, so committing only this session's hunks would leave HEAD unrunnable. Knowledge ROI: medium. Action: owner decision on scope.
Open Questions: Commit the shared files whole (with 0135e636's idle hunks) or everything idle (incl. the active-config edit), or only the cleanly separable set?
Next Step: owner decision, then stage by name and commit.
---
