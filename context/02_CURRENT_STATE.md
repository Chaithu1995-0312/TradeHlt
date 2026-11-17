# 02 · Current State

> **GENERATED — do not edit by hand.** Regenerate with `python scripts/context/build_context.py` (the `Compile` trigger).
>
> A *derived view*, not a source of truth (MULTI_LLM_PROTOCOL.md §2: Shared Context is never authoritative on conflict). Edit the source, then re-Compile.
>
> **Sources:** configs/production/ACTIVE_VERSION, configs/production/v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11.json, assistant_project.md, multi_llm/build_queue.jsonl


## Runtime truth (Tier 0)

- **ACTIVE_VERSION:** `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11`  (branch-scoped — see CLAUDE.md §4.0)
- **git branch:** `semanticos_impl`


## Account the goal is judged on

- **active account:** `D` — FundedNext Stellar 2-Step 6K, Phase 1 (assumed terms, not purchased)
- **capital:** 504000 INR
- **firm rules:** FundedNext Stellar 2-Step (assumed) - Phase 1: target $480, daily loss $300, max loss $600, min trading days 5, period 365 days
- **own limits:** max_sl_fraction_of_trade 0.15, max_daily_loss_pct 4.5, max_portfolio_risk_pct 1.5

## Queue status (multi_llm/build_queue.jsonl)

- done: 92, in_progress: 12, open: 1, parked: 130, pending: 396, superseded: 1, testing: 1

In progress / testing / open:

- `STORY-13.20` [testing] [BUG] capture_tv.py reads ev['event']; fresh shot plan has no event key
- `STORY-25.1` [in_progress] Phase 3: corpus-read migration â€” ratchet-lint now, manual adjudication of the real 212
- `STORY-37.6` [in_progress] Plan: Make ZoneGate `k` configurable (config-first) + clean up the dead per-zone path
- `STORY-81.2` [in_progress] Standing duty: append change summaries for other LLMs
- `STORY-81.6` [in_progress] Standing: report all material Grok Bot updates to User (chat + track)
- `STORY-84.3` [in_progress] L-C engines/execution/features/inout/live (mt5_bridge.from_prod_config)
- `STORY-85.5` [in_progress] L-E whole-codebase census closure
- `STORY-85.8` [open] Engine Trade.pnl drops the runner leg after TP1; engine TP1 split hard-coded 0.5 while the ledger reads config
- `STORY-87.1` [in_progress] Bar-time record contract: every flow stage records timeframe, bar open/close UTC, clock id, decision bar vs fill bar
- `STORY-87.2` [in_progress] Timeframe build M5..W1 from one aggregation authority, parity vs MT5 native H1/H4
- `STORY-87.6` [in_progress] Per-trade evidence via research.trade_trace incl. bar-time fields and constraint verdicts; results page
- `STORY-87.8` [in_progress] Exploration on the train window (slices first), then one holdout shot per (instrument, direction, strategy, timeframe)
- `STORY-87.9` [in_progress] Risk report from the results: binding constraints, losing streaks, daily-cap hit rate per timeframe, ATR sizing (information only)
- `STORY-87.10` [in_progress] Test design review and coverage: each agent reviews the other's tests with a planted-break check; per-package coverage measured

## Latest backtest runs (newest 5 run folders under results/; results/ is not tracked)

git / dirty read `not recorded` / `None` for runs made before the manifest's provenance block (2026-11-16).

| run | instrument | bars from | to | trades | config | git | dirty | window of |
|---|---|---|---|---|---|---|---|---|
| run_20261112_160647 | XAUUSD | 2026-08-06 | 2026-11-06 | 2 | v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11 | not recorded | None | whole corpus |
| run_20261112_143020 | XAUUSD | 2026-08-06 | 2026-11-06 | 2 | v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11 | not recorded | None | whole corpus |
| run_20261107_010143 | XAUUSD | 2026-08-06 | 2026-11-06 | 0 | v2_htfcrt_2026_08 | not recorded | None | whole corpus |
| run_20261101_223905 | XAUUSD | 2026-04-21 | 2026-05-21 | 0 | v2_htfcrt_2026_08 | not recorded | None | whole corpus |
| run_20261007_051216 | XAUUSD | 2026-07-06 | 2026-08-07 | 0 | v2_htfcrt_2026_08 | not recorded | None | whole corpus |

## Recent SESSION LOG (last 5)

- **2026-11-16 (IST)** — Recorded the gaps between the common concept meanings and the repo definitions (user: "Document the gaps")
  - next: User decision on the docstring; commit the explicit paths only (concept_contracts.yaml, mkt_semantic_formulas.html, assistant_project.md), and only if asked.
- **2026-11-16 (IST)** — User asked for the next step after the concept-gap record
  - next: User decision.
- **2026-11-16 (IST)** — Commit of the working tree (user: no other sessions are working) + check for bugs
  - next: User decision.
- **2026-11-16 (IST)** — User asked whether the codebase is semantically equivalent to the common ("trained") trading-concept meanings
  - next: superseded by the next entry.
- **2026-11-17 (IST)** — Schema 11.0: seven vector slots carry the common meaning of their names (user: semantic equivalence is a hard constraint, no parity needed, one update, go ahead with all rules) — F-133
  - next: user decision on committing while the other session's files are red; then a short XAUUSD window backtest on schema 11.0.

## NEXT_10_STEPS (from multi_llm/build_queue.jsonl)

The first pending stories in queue order. Status is as recorded in the queue; it is not checked against the code.

- `STORY-3.5` (Epic 3) Findings Applier Module · conf 75%
- `STORY-3.6` (Epic 3) Validate Finding Directives via Backtest · conf 70%
- `STORY-4.1` (Epic 4) Create `TradingDomain` Abstract Base Class · conf 90%
- `STORY-4.2` (Epic 4) Implement `CryptoSpotDomain` · conf 85%
- `STORY-4.3` (Epic 4) Implement `ForexDomain` (Dormant â†’ Extant) · conf 70%
- `STORY-4.4` (Epic 4) Create Domain Stubs · conf 95%
- `STORY-5.1` (Epic 5) Create `TradingStyle` Abstract Base Class · conf 90%
- `STORY-5.2` (Epic 5) Classify 10 Existing Strategies Under Styles · conf 75%
- `STORY-5.3` (Epic 5) Add TrendFollowing Style + MA_Cross Strategy · conf 80%
- `STORY-5.4` (Epic 5) Style-Scoped Engine Completeness Check · conf 60%
