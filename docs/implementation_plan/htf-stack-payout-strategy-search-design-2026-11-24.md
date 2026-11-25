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

## 7. Staged search — detailed, for owner review (NOT built, NOT run)

Owner 2026-11-25: "full grid and reviewing staged in detail". The full grid (§6.3) is built and run
(§8). This section lays out the staged alternative so it can be judged against the grid's result.

### 7.1 What a stage is

Each stage adds one layer to the candidates that survived the stage before, and tests only the new
combinations.

| Stage | Adds | Candidate = | Entries tested | Size (role list as approved) |
|---|---|---|---|---|
| 1 | context | (context FM, timeframe, state) × direction, per pair | track A: CRT entries whose context state matches; track B: every trigger bar whose context state matches (no setup, no trigger FM) | 324 options × 2 directions × 4 pairs = **2,592** per track |
| 2 | setup | stage-1 survivor × (setup FM, timeframe) | the survivor's entries where the setup is active | S1 × 30 or 60 per pair (S1 = stage-1 survivors) |
| 3 | trigger (track B only) | stage-2 survivor × trigger FM | the survivor's entries where the trigger is active on the trigger bar | S2 × 41 |
| 4 | payout | stage-3 (B) / stage-2 (A) survivors | one trade at a time, `payout_goal` | survivors only |

Each stage is one Benjamini–Hochberg family per track (q = 0.10, n ≥ 30, the contract's values).
Example: 5 stage-1 survivors and 4 stage-2 survivors give track B families of 2,592, at most
5 × 60 = 300 and at most 4 × 41 = 164 tests, against 4,782,240 in one family on the grid.

### 7.2 The catch: selection on the same data

If all three stages test on the same seven train windows, stage 2 only sees context options that
already looked good on those windows. Its p-values are then conditional on a selection made with the
same rows, and the per-stage BH no longer controls the false-discovery rate of the whole search
(selective-inference bias; the survivors are optimistic). Two ways out:

- **A. Split the windows between stages (recommended if staged is chosen).** Stage 1 on windows 1–3
  (2024-11-21..2025-08-20), stage 2 on windows 4–5 (2025-08-21..2026-02-20), stage 3 on windows 6–7
  (2026-02-21..2026-08-19). Each stage's test then uses rows the earlier selection never saw, so each BH
  family is valid on its own. Cost: each stage sees about 2–3 windows of trades, so fewer candidates
  reach n ≥ 30, and an effect that changes over time can pass stage 1 and fail later — which is also
  the information the holdout would give.
- **B. Same windows, conservative accounting.** Run every stage on all seven windows and charge each
  stage's threshold for the whole tree it came from (stage-2 threshold divided by the stage-1 family
  size, and so on). This removes most of the gain over the grid; not recommended.

### 7.3 What else staging changes

- **It can miss combinations.** A setup or trigger that only works inside a context that does not pass
  stage 1 on its own is never tested. The grid tests it (with the full penalty).
- **Order is a choice.** Context → setup → trigger follows the layer design; another order (trigger
  first) gives different survivors. The order must be fixed before the run.
- **Track A has two stages** (its trigger is the CRT entry). Its grid family is already 116,640, so
  staging helps it less than track B.
- **Holdout unchanged.** The best staged candidate still competes for the one-shot holdout with the
  grid's best and the two F-138 leads; the owner picks after train results.

### 7.4 What would be built

`stack_search.search` already builds every mask and test the stages need. Staging adds: a stage
loop that keeps only survivors' option indices, the window split of §7.2 A as a declared constant,
and a stage column in the output. No new FM, config key or flag.

## 8. Full grid — built and run 2026-11-25 (owner: "full grid")

Status: **VERIFIED as run; result null** (no candidate credible). Finding F-139.

### 8.1 What ran

`src/research/study/stack_search.py` + `scripts/research/stack_search.py` (study envelope, W4): frames
phase once per train window (7 runs `results/studies/stack_search/20261124T183430Z-b34bf0` ..
`20261124T183936Z-2f3003`), search phase once (`20261124T185316Z-2ac7c1`; `--source` = the reserved
holdout window, NOT read). Runner rules fixed in the module docstring: one-day horizon (M15 96, H1 24),
PRIMARY close-only arm, fixed_atr for track B and structural for track A, measured cost model, states
cut on pooled train values, context/setup read only closed higher-timeframe bars, one BH family per
track, n ≥ 30, payout on the top 50 positive-mean candidates per track plus up to 200 survivors, one
trade at a time, P/L = net R × $90.

### 8.2 Size actually tested

| Track | Planned (§6.3) | Built | Tested (n ≥ 30) | BH survivors | First-rank threshold |
|---|---|---|---|---|---|
| A (CRT trigger) | 116,640 | 86,544 | 20,704 | 65 | 4.8e-6 |
| B (trigger FM) | 4,782,240 | 2,942,496 | 2,145,840 | 1,534,756 | 4.7e-8 |

Built < planned because W1 features exist in only 4 of 7 windows (3 windows: NO_SWEEP_IN_HISTORY),
FM-022 / FM-023 are price-unit forms not measured (their scale-free FM-030 / FM-031 are), and some FMs
have fewer observed states than the role file's `context_states`.

### 8.3 Why the survivor count means nothing

- **The test is against 0, and the baseline loses.** Every-bar entries lose on average after cost
  (all 7 windows pooled: M15 long −0.24R, short −0.33R; H1 long −0.12R, short −0.34R). 93 % of tested
  track-B candidates have a negative mean, so most "survivors" are losing subsets significantly below 0.
- **Entries overlap.** Neighbouring trigger bars share a one-day walk, so n counts the same price move
  many times and p-values are far too small (min p 4e-137).
- **Track A:** all 65 survivors have negative means (CRT entries to avoid, not to take). Best
  positive-mean track-A candidate: p 6.7e-5, above the family threshold.
- **Track B's positive side is drift.** The 50 best positive-mean candidates are all LONG and all use a
  W1 context in a weekly-uptrend state (e.g. FM-329 / FM-030 / FM-041 / FM-326 at W1). W1 exists only in
  windows 4–7. The top candidate by total paid (D1→H1, FM-329@W1 T3, setup FM-311@H4, trigger FM-321@H1)
  has entries in 2 windows only (2025-08-21..2026-02-20, +1.08R and +0.69R); its context alone loses
  −0.66R in the next window. Taken one trade at a time it is 39 trades, p 3.2e-4; the best one-at-a-time
  p among all measured track-B candidates is 3.0e-6, above the 4.7e-8 threshold.
- **Duplicates.** Several role FMs are two forms of one quantity (FM-021 / FM-311, FM-065 / FM-093,
  FM-079 / FM-256 give identical results), so the family counts the same test more than once.

### 8.4 Payout figures (descriptive, not a claim)

Of 356 payout-simulated candidates, 79 have at least one path with a paid cycle ≥ $20 (track A 38,
track B 41). Largest single payout $747.27; largest total paid by one path $1,225.22 (the drift candidate
above: 23 paths, 19 pass phase 1, 10 reach a payout, first payout after 44 days). These come from the
same time-clustered trades, so they show the payout machinery works on real trade lists, not that any
strategy pays.

### 8.5 What would make a grid answer meaningful (owner decision, not done)

1. Test each candidate against the **same-direction every-bar baseline of the same windows** (excess
   net R), not against 0, so cost and trend drift cancel.
2. Test on the **one-trade-at-a-time** sequence (no overlap), as the payout already does.
3. Require the effect in **at least k of the windows it trades in** (the F-138 per-window check made a
   rule before the run).
4. Drop duplicate FM forms from the role list (one per quantity) or count them once.
5. Or switch to the staged search of §7 with the window split (§7.2 A), which also fixes 1–3 per stage.

## 9. Corrected grid — built and run 2026-11-25 (owner: "corrected grid")

Status: **VERIFIED as run; result null** — indistinguishable from a rotation null. Finding F-140.

### 9.1 Rules (fixed before the run; `stack_search` module docstring)

1. Outcome = **excess net R** over a baseline of the same window, timeframe and direction (track B: the
   every-bar mean; track A: the mean of all CRT entries).
2. Standard errors **clustered by (window, UTC day)**; n ≥ 30 and ≥ 2 days; BH q 0.10 per track.
3. **Duplicate FM forms** (identical state codes on the trigger bars) tested once: 24–31 dropped per stack.
4. **Pass** = BH survivor, excess > 0, **window rule** (≥ 5 entries in ≥ 3 windows, excess > 0 in ≥ 2/3 of
   them), and **one trade at a time** excess > 0 with plain p ≤ survivors × q / tests.

Search run `results/studies/stack_search/20261124T192320Z-4224ae` (same seven frames runs as §8).

### 9.2 Result and the null control

| | Real | Null seed 1 | Null seed 2 |
|---|---|---|---|
| Track A tested / BH survivors / confirmed | 12,072 / 3 / 0 | 12,072 / 0 / 0 | 12,072 / 2 / 1 |
| Track B tested | 1,236,194 | 1,236,194 | 1,236,194 |
| Track B tests with p ≤ 0.05 | 76,542 | 70,790 | 77,430 |
| Track B BH survivors (positive) | 2,702 (1,475) | 4,549 (2,241) | 5,100 (2,227) |
| Track B meeting the window rule | 821 | 788 | 1,240 |
| Track B confirmed one at a time | **118** | **72** | **97** |

Null control (scratch `null_control.py`, descriptive): the same frames, roles and rules, with each
window's trigger-bar outcomes (both directions, with their walk lengths) rotated by a random 5–25 whole
days, and CRT outcomes rotated within window and direction. Feature states stay in place, so any
state→outcome link is broken while each series keeps its own persistence. The pipeline then "confirms"
72 and 97 candidates: the real 118 sit just above two null draws, with fewer BH survivors and about the
same number of p ≤ 0.05 than the nulls. Two seeds are a small reference set, but nothing in the real run
stands out from them.

What the real confirmed set looks like (descriptive, scratch `confirmed_check.py`): 111 of 118 have
positive net R one trade at a time (median +0.24R); they form 57 distinct trade sets (Jaccard > 0.5);
18 are positive in every window they trade. The null shows that a set like this is what the search makes
from noise.

### 9.3 Why the corrected test is still too permissive

Higher-timeframe states (W1/D1/H4 context, H4/H1 setup) persist for days to weeks, and gold trends over
days to weeks. Two persistent series line up by chance far more often than day-level clusters allow, so
day-clustered p-values are too small; the window rule and the one-trade-at-a-time check do not remove it.
A valid threshold for this search has to come from the rotation null itself (the null's best p, or the
null's confirmed count as the false-positive rate), or from week-level clusters, or from testing on
windows the selection never saw (§7.2 A). Not done: owner decision.

## 10. Staged search, window split, null-calibrated pass bars (owner 2026-11-25)

Owner chose both: "Staged search with a window split" and "Null-calibrated grid". Rules below are fixed
BEFORE the run (`src/research/study/stack_staged.py` constants and docstring).

### 10.1 Rules

1. **Window split** (§7.2 A), train windows in date order: stage 1 *context* on windows 1–3
   (2024-11-21..2025-08-20), stage 2 *setup* on windows 4–5 (2025-08-21..2026-02-20), stage 3 *trigger*
   on windows 6–7 (2026-02-21..2026-08-19). Each stage tests only rows the earlier selection never saw.
2. **Candidates per stage:** stage 1 = context option × direction, per pair and track (no setup, no
   trigger FM); stage 2 = stage-1 survivor × setup; stage 3 = stage-2 survivor × trigger FM (track B), or
   the stage-2 survivor itself on stage-3 windows (track A, trigger = CRT entry). A survivor keeps its
   direction.
3. **Test** as §9.1: excess net R over the same window/timeframe/direction baseline, day-clustered,
   n ≥ 30 and ≥ 2 days, positive mean only.
4. **Pass bar from the null** (replaces BH): for each stage and track, 200 rotations of the stage's
   outcomes (each window's trigger-bar outcomes and validity rotated by a random 5–25 whole days, shared
   by every pair and direction on that timeframe; CRT outcomes rotated within window and direction;
   states stay in place). The stage's threshold is the 10 % quantile of the null's **smallest
   positive-mean p over the whole stage family** (family-wise error 0.10 per stage and track). A candidate
   passes the stage when its p is at or under that threshold; at most 25 per (pair, track, direction),
   best p first. Seed 20261125.
5. **Final pass** = passes stage 3 and, one trade at a time on windows 6–7, keeps an excess mean > 0.
   Payout (`payout_goal`, P/L = net R × $90) is measured for final passes on windows 6–7 only
   (descriptive).
6. State cuts (terciles) stay those of the pooled train FEATURE values (no outcomes), as §8/§9.
   Holdout not read.

A stage that passes nothing ends that track: the answer is "no layer beats its own null".

### 10.2 Result (run 2026-11-25, `results/studies/stack_staged/20261125T043121Z-e72437`) — finding F-141

Status: **VERIFIED as run; result null.** Stage 1 passes nothing on either track, so stages 2–3 test nothing.

| Stage 1 | Tests | Null threshold (10%) | Null median best p | Real best p |
|---|---|---|---|---|
| Track A (CRT) | 748 | 5.9e-5 | 1.8e-3 | 6.0e-3 |
| Track B (every bar) | 1,058 | 4.2e-11 | 1.4e-4 | 2.4e-3 (H4→M15 long, FM-098@H4 = 0.0) |

Flaw found after the run: the rules had no minimum day count, so contexts seen on 4–7 days drive the
null's smallest p (unreliable cluster SE). Descriptive check, 60 rotations: with a floor of 10 / 20 / 30
days the track-B threshold is 2.1e-4 / 5.8e-4 / 9.7e-4 and the real best p 2.4e-3 / 2.4e-3 / 6.3e-3,
at or above the null median at every floor. The null result does not depend on the flaw. Rotation step
note: 96 bars per "day" vs ~75 M15 bars per calendar day in this corpus, so shifts are random bar
counts, not whole days (valid rotation; wording only).
