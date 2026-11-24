# Timeframe stack + payout goal: strategy search design (DRAFT for owner review)

Date: 2026-11-24 · Status: **IN_PROGRESS — decisions 1–4 approved by the owner 2026-11-24 ("Approved
Implement"); payout path, account keys and the role draft built (§6); the search runner waits on the
role-list approval and the search-size ruling (§6.3)**
Parent: FM walk-through after F-136 / F-137 / F-138 (`docs/current-findings.md`).

## 1. Why

F-136…F-138 showed that no measured input separates winning from losing CRT entries, and that
the engine enters too rarely on D1 / H4 / W1 to test there (W1 0 entries, D1 at most 22 over 7
train windows). The trade count, not the walk rule, is the limit. The owner's direction
(2026-11-24):

- higher timeframes give **context**; pick the timeframe pair (H4→M15 or any other) that moves
  toward the goal;
- link **FM ids** so a strategy is built from, and traceable to, registered FMs;
- the goal is **payout**, not a fixed trade count: record **max payout** and a **min payout**
  check;
- "min payout" = **the firm's minimum withdrawal, crypto or card = $20**;
- run **both trigger tracks in parallel** and record both.

## 2. Design

### 2.1 Three layers, each on its own timeframe

| Layer | Timeframe (candidates) | Answers | Example FM categories |
|---|---|---|---|
| Context | W1, D1, H4 | trade or not, and which direction | Trend, MarketStructure, Liquidity, Price (location in range) |
| Setup | H4, H1 | an event opens a trade window | Liquidity (sweep), MarketStructure (displacement), Retest |
| Trigger + exit | M15 (H1 for the H4→H1 pair) | exact entry, stop, target | CandleGeometry, Momentum, Retest, Volatility |

Point-in-time rule: a lower layer reads only higher-timeframe bars **closed** at the lower bar's
time. Higher timeframes are projected from M15 by `research.resample` with
`calendar_for_instrument` (the same route as stack contract V2), not loaded separately.

Timeframe pairs searched: **D1→H1, D1→M15, H4→M15, H1→M15**, with W1 allowed as a context-only
layer. Every study run still covers all five timeframes (owner rule 2026-11-20).

### 2.2 FM roles (new registry work)

Measured 2026-11-24: `configs/formulas/market_ontology.yaml` holds **316 FM ids**; 212 carry a
`taxonomy.category` (MarketStructure 62, CandleGeometry 33, Liquidity 26, Price 25, Volume 15,
Volatility 12, Momentum 12, Retest 10, Trend 9, Time 5, Risk 2). **No FM carries a strategy role
(context / setup / trigger / exit) or a timeframe it is meant for.**

Proposal: an additive registry field `strategy_roles: [context|setup|trigger|exit]` per FM,
added under the ontology evolution contract (§6.6: flat, additive, version bump, no new
flags). Timeframe is **not** stored on the FM — an FM is a formula and runs on any timeframe;
the timeframe belongs to the candidate. Each candidate is recorded as
`{context: (FM id, tf, state), setup: (FM id, tf), trigger: (FM id, tf), exit: geometry}`.

Open: who assigns the roles. Proposal — Claude drafts them from each FM's `semantics` text,
the owner approves the list before any run (it fixes the search size, see 2.5).

### 2.3 Two trigger tracks, in parallel

- **Track A — CRT trigger:** the engine's own CRT entry on the trigger timeframe; context and
  setup layers act only as filters on it.
- **Track B — any trigger FM:** any FM with role `trigger` may fire, under the same context and
  setup layers.

Same train windows, same cost model, same payout simulation; one report with a row per
candidate and a `track` column. Each track has **its own** multiple-testing family, so the
larger Track B search does not penalise Track A.

### 2.4 Goal: payout under the account D rules

Each candidate's train trades are run through the account:

1. **Phase 1** — target $480, daily loss $300, max loss $600, 5 trading days.
2. **Phase 2** — target $300, same loss limits, 5 trading days.
3. **Funded** — 80 % reward share; first reward after 21 days, then every 14 days
   (`payout_option_assumed: 21_days`); a cycle whose share is **below $20 pays nothing that
   cycle and carries forward**; processing fee up to 3.5 % taken from each payout.

Recorded per candidate, per track:

- **min payout check:** PASS when at least one funded cycle reaches the $20 minimum
  withdrawal; also the number of such cycles and days to the first one;
- **max payout:** the largest single payout after fee, and the total paid over the train span;
- phase outcomes (PASS / DAILY_BREACH / OVERALL_BREACH / TIMEOUT) and the trade count, as
  diagnostics. **There is no trade-count gate**: too few trades shows up as no payout.

Reuse: `core.firm_rules.replay_trials` (one trial started at each trade, firm rules plus the
account's own admission) and `FirmRules.payout_split_usd`. Phase 2 and the funded payout cycle
do not exist in code yet: they extend `core.firm_rules` (one place), they are not a local copy.

### 2.5 Evaluation and holdout

- Train windows only: the 7 windows 2024-11-21..2026-08-19, each ≤ 3 months.
- Search size = (context FM×state×tf) × (setup FM×tf) × (trigger FM×tf) × directions; computed
  and shown to the owner **before** the run. A per-track Benjamini–Hochberg correction on a
  per-candidate edge test (net R after cost) runs beside the payout numbers.
- The holdout 2026-08-21..2026-11-20 stays one-shot and unspent. It competes between this
  design's best candidate and the two F-138 leads; the owner picks after train results.

## 3. Config facts and gaps (measured 2026-11-24)

Active version `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11`,
`capital_management.active_account = D`.

| Item | Where | State |
|---|---|---|
| Phase 1/2 targets, loss limits, 5 days, 80 % share | `accounts.D._phases`, `accounts.D.firm_rules` and `configs/research/accounts/account_d_stellar_2step_6k.json` | present (FundedNext KB 2026-11-13, re-read 2026-11-23) |
| Payout cycle 21 then 14 days | research account file only (`payout_option_assumed`) | present, **assumed** option |
| Minimum withdrawal $20 | FundedNext help article 12673935 (read 2026-11-24) | **missing from config** → new required key, no default |
| Processing fee ≤ 3.5 % | same article | **missing from config** → new required key, no default |
| Account D user-side limits ($90 stop, 4.5 %/day) | `accounts.D` | copied from C; owner confirmed per the config comment |
| `goal.trades_per_month` min 20 / target 40 | active config `goal` (G001, `enforce: false`) | **conflicts** with the owner's 2026-11-24 "don't fix trades" direction — needs an owner ruling; not changed here (active config) |

## 4. Out of scope

No production config change, no `ACTIVE_VERSION` change, no holdout use, no live wiring.
Track B does not add new FMs; it only uses registered ones.

## 5. Decisions needed from the owner

1. Approve the three-layer design and the four timeframe pairs.
2. Approve the additive `strategy_roles` registry field and who drafts the role list.
3. Approve adding `min_withdrawal_usd: 20` and `payout_fee_fraction: 0.035` to account D
   (research account file first; active config only with explicit approval).
4. Rule on `goal.trades_per_month` in G001 versus the payout goal.

## 6. Implementation log

### 6.1 2026-11-24 — built (owner: "Approved Implement")

| Piece | Where | State |
|---|---|---|
| Payout path C0.6: phase 1 → phase 2 → funded cycles, $20 minimum (below it carries), 3.5 % fee, balance back to $6,000 after a paid cycle (assumed) | `src/core/firm_rules.py` `PayoutRules`, `payout_path`; trial loop shared with `replay_trials` (`_trial`, `_breach`, same results) | VERIFIED by `tests/core/test_firm_payout_path.py` (9, synthetic trades, 0.3 s) and the existing firm-rule tests (31 passed) |
| Payout goal C10.6: one path per firm day with a trade; min payout check, max single payout, max total paid, days to first payout | `core.firm_rules.payout_goal` | VERIFIED on synthetic trades; not run on any strategy |
| `min_withdrawal_usd: 20`, `payout_fee_fraction: 0.035` (decision 3) | `configs/research/accounts/account_d_stellar_2step_6k.json` `phases.funded`, strict (`ConfigKeyMissingError` when absent) | done; active config NOT changed |
| Role list draft (decision 2: Claude drafts, owner approves) | `configs/research/fm_strategy_roles.yaml` (`status: DRAFT`), loader `src/research/study/fm_roles.py` | DRAFT; `require_approved` refuses any run until `status: APPROVED` |
| Stacks (decision 1) | the role file's `stacks`: D1→H1 (context D1/W1, setup H4, trigger H1); D1→M15 (D1/W1, H4/H1, M15); H4→M15 (H4/W1, H4/H1, M15); H1→M15 (H1/W1, H1, M15) | written as a rule the owner can read; `fm_roles.load` checks setup and context sit above the trigger |
| G001 `trades_per_month` (decision 4) | active config `goal` | NOT changed (active config). For this search the payout goal replaces the trade-count goal; G001 stays `enforce: false` |
| Equation rows | `docs/architecture/target_state_equation.md` C0.6, C10.6 | added; target page rebuilt |

Design deviation (recorded, not silent): §2.2 said the roles would be an additive field in
`market_ontology.yaml`. The ontology is `authority: user_approved`, and an unapproved draft must not sit
inside it, so the draft is a separate file covering every registry id (a test fails when the two drift).
On approval the owner chooses: keep the file as the role authority, or move the approved roles into the
ontology under §6.6 (version bump).

### 6.2 Role draft, measured 2026-11-24

316 registry FMs (same count as §2.2): 59 context, 30 setup, 41 trigger, 12 exit (an FM may hold more
than one role); 177 carry no role — raw source fields (37 in `source_inputs`), engine-internal
decision-chain formulas and thresholds, deprecated / retired FMs, and price-unit quantities that strategies
read through their scale-free forms. Context FMs try 162 states in total (registered states; 2 for a
presence flag; 3 train terciles for a continuous value).

### 6.3 Search size (design §2.5), shown before any run

| Pair | Track A (CRT trigger) | Track B (any trigger FM) |
|---|---|---|
| D1→H1 | 19,440 | 797,040 |
| D1→M15 | 38,880 | 1,594,080 |
| H4→M15 | 38,880 | 1,594,080 |
| H1→M15 | 19,440 | 797,040 |
| **Total** | **116,640** | **4,782,240** |

(context options 324 per pair = 162 states × 2 context timeframes; setup 30 FMs × setup timeframes;
trigger 1 or 41; × 2 directions.) In a Benjamini–Hochberg family of 4.8 million the first-ranked test needs
p ≤ 0.10 / 4,782,240 ≈ 2e-8, which train-window trade counts are unlikely to reach (UNVERIFIED until a
candidate is measured). Before a runner is built the owner rules
on the search shape: full grid as designed, or a staged search (context alone, then add setup to the
survivors, then trigger), which keeps each family to hundreds or a few thousand tests. Not decided here.
