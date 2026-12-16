# Multi-timeframe lifecycle calibration: study design (DRAFT)

Status: **DESIGN DECISIONS D1–D6 ACCEPTED by the owner 2026-11-30 ("Accept all six"). Not approved to
run: stage 0 is the next step, and each stage gate still applies.** Written 2026-11-30 (IST).
Decision record (owner answers verbatim, change log): `HtmlArtifacts/lifecycle_calibration_decisions_20261130.html`.
Any change to a decision below needs a new owner answer recorded there first.
No code, config, `ACTIVE_VERSION`, finding or measurement contract is changed by this file.

## 2026-11-30 owner-authorized scope extension

The owner instructed "Register fm and continue no gaps" after the lifecycle measurement
discussion. This extends the earlier no-new-FM scope only for FM-337 event age,
FM-338 declared-invalidation distance in price ATR, and FM-339 explicit parent-child
direction agreement. These are registered observations, not calibrated filters.
Canonical implementation: `src/features/lifecycle_math.py`; research adapter:
`round1_lifecycle_measurements` in `src/research/study/lifecycle_profiles.py`.
All require typed setup/event/clock/publication references. Generic per-candle studies
exclude them with `requires_event_binding`; expiry remains ledger metadata.
The frozen engine inputs, S0-C committed-checkpoint prerequisite, CPU replay/counts
sequence, sealed holdouts and separate D6 profit-scoring approval remain in force.

## 1. Question and success

**Owner objective:** calibrate the multi-timeframe lifecycle against profitable entry–SL–TP opportunities.

**Question.** Is there a *region* of lifecycle numbers whose closed-bar entry decisions earn more, net of
cost and swap, than same-window entries chosen without them, and enough to matter for account D?

**Success** reuses the metric already frozen on 2026-11-25 (G0, `DC-FM-GPU-02` §2); this design does not
define a second one (§7, §8). "No region qualifies" and "too few trades to judge" are valid final results.

## 2. Existing authorities and earlier results

Read from the saved documents and source; nothing was rerun for this design.

| Source | What it settles |
|---|---|
| [`DC-FM-GPU-02`](../../multi_llm/design_cards/draft/DC-FM-GPU-02.md) (draft card; G0 itself frozen) | pass metric; 7 train windows 2024-11-21..2026-08-19; holdouts; GPU **parked** until a new CPU lead passes its G2 gate; stop rule "do not search harder" |
| `research.study.comparison_contract` (2026-11-30, **other session**, uncommitted; reports 32 targeted regressions passed, whole-tree completion BLOCKED) | the execution ruler; 12 lifecycle numbers that may differ between candidates; `freeze_contract` / `require_comparable`. [Page](../../HtmlArtifacts/fm_binding_comparison_20261130.html) |
| Same page | 13 FM binding defects repaired. Still to resolve or exclude before lifecycle search: FM-025 reference declaration; breaker lifecycle FM-077/099/254; W1 prior day FM-079/080/256/257. FM-325 unavailable. Study inputs need regenerating |
| F-086, F-139 to F-143 | the all-bar opportunity map and fixed-lifecycle context searches found nothing usable |
| `docs/analysis/crt-threshold-sweep-xauusd-2026-10-31.md` (older version `v2_htfcrt_2026_08`) | 13 numbers one step each way, about 3.6 months: no setting booked more than 1 trade; reset arms added none |
| Saved note, 2026-11-14 (scratch, not a finding) | engine books about 0.1–0.3 trades per 14 days |

Since the 10-31 sweep the active version has changed (`htf_reset_exempt_sweep` and
`htf_reset_exempt_displacement` are both true; reset clock `calendar`), so that sweep must not be assumed
to hold for it.

**Conflict for the owner (D6).** `DC-FM-GPU-02` §3.2 records that G0 approved *not* searching the
CRT-engine threshold candidates now, and opens them only if a CRT lead passes G2. G2 failed. Calibrating
lifecycle numbers appears to reopen that decision. Which of the numbers in §4 are among those threshold
FMs has not been matched.

## 3. The two maps

### Map A: opportunity labels (hindsight only)

- Rows: every closed trigger bar × LONG and SHORT. Exists as track B of
  `src/research/study/stack_search.py` (M15 and H1, fixed-ATR geometry, one-day horizon).
- Walker and costs: the existing production kernel with measured cost and overnight swap. No second walker.
- This is the ruler's **`barrier_reference`** scope (observation-close entry, stop first, no engine
  invalidation). Candidate trades are **`full_engine`** scope (approval-bar close, sweep-extreme stop with
  0.2 ATR buffer, TP2 = 2R, engine exits). The two are never pooled or ranked against each other.
- `research/oracle/lifecycle_alignment.py` is not the reference: it declares barrier-only labels without
  engine-exit parity.
- A label says a trade would have paid. It never enters a decision.

### Map B: lifecycle record (decision time only)

One record per (candidate, trigger bar, direction), from bars closed by that time. Per timeframe
(W1, D1, H4, H1, M15): `state`, `direction`, `founding_ref`, `age_bars`, `transition_reason`,
`invalidation`, `expiry`, `available_at` (≤ decision time). Which fields the engine events already carry
is **UNKNOWN** until stage 0.

**Monthly:** a description column from completed months only; not a search input in round 1. The
mandatory five-timeframe rule is unchanged.

## 4. Candidates

| Kind | Example | Rule |
|---|---|---|
| Calibration | changing a declared lifecycle number | same hypothesis, one grid |
| New hypothesis | entering at an earlier stage than the engine does | named, counted, and given its **own** execution contract |
| Redefinition | changing what "sweep" means | outside this study; needs a new FM and version |

**Entry stage** (proposed): engine-booked entry (the ruler's primary basis), plus sweep, displacement and
expansion as new hypotheses; retest as a fourth. The ruler covers only the approval-close entry, so each
earlier stage needs a distinct contract, defined and agreed at stage 0.

**Round 1 numbers** (proposed). All three are in the ruler's 12 variable fields. `extension_reset_fib`
was in an earlier draft and is removed: the ruler holds it fixed.

| Number | Lower | Current | Upper | Why |
|---|---|---|---|---|
| `retrace_reset_pct` | 0.618 | 0.786 | 1.0 | resets limited frequency in the 10-31 study |
| `max_sweep_age_candles` | 20 | 40 | 80 | how long a sweep stays usable |
| `atr_min_displacement` | 0.9 | 1.2 | 1.5 | changed setup counts in the 10-31 study |

27 lifecycle candidates, each a **full engine replay**; old event or trade lists are never filtered.
Entry stages read the same replay: 27 × 5 = **135 cells**, directions pooled. Every cell counts in the
multiple-testing family. Level legality under the engine's validation is **not yet checked**.

- Overrides are applied in memory (`production_config.config_overrides`, as `stack_engine` does). No
  config file, no new switch.
- Round 1 varies the **M15** lifecycle only; W1, D1, H4 and H1 run once with their current declared knobs.
- Account D rules, costs, TP2-only and the ruler are fixed. No early-exit, partial or trailing research.
- Every ranked pair must pass `require_comparable`, and the executor must show its fills and exits used
  the recorded ruler (the contract itself records `execution_verified=false`).

## 5. Data

| Block | Bars | Use |
|---|---|---|
| Train | the 7 G0 windows, 2024-11-21..2026-08-19, walks cut at 2026-08-20 | all searching. Already read by earlier studies: it can suggest, never confirm |
| Sealed holdouts | as listed in `DC-FM-GPU-02` §11 | **not read by this study.** The card's CRT forward holdout starts 2026-11-21 (usable about 2027-02-20). A descriptive live scan on 2026-11-29 already read 2026-11-23..27 (F-148) |
| Confirmation | bars after this study's freeze date | one test of one frozen rule |

Existing envelope rules apply: at most 3 months per run, all five timeframes, synthetic bars only in
tests. Observation logs stay off where proven decision-neutral; check free space on D: first.

## 6. Frequency gate (before any outcome is read)

Count each cell's entries **one trade at a time** over the 7 windows. Read counts and times only.

- **G0 floor: n ≥ 100.** Over 21 months that is about 4.8 trades a month (about 2.2 per 14 days).
- **Stop rule:** if no cell reaches it, the result is "this lifecycle cannot be calibrated at this trade
  count". The next move is a new setup definition, decided by the owner. The floor is not lowered after
  counts are seen.

**This is the likely outcome for engine-booked entries:** the saved rate is 0.1–0.3 per 14 days. Whether
earlier stages trade often enough has not been measured.

**Power, as planning arithmetic.** With an assumed spread of 1.45R per trade, 100 trades separate from
zero, at two standard errors, only an edge of about +0.29R, before any search correction. Detecting
+0.19R (the account D note's gap) takes about 233. Passing G0 at n = 100 therefore does not mean a
+0.19R edge would have been seen.

## 7. Measures

**Pass metric (G0, unchanged):**

1. **Edge:** detrended net R per trade > 0 (net of cost, minus the mean of all entries with the same
   trigger timeframe, direction, exit geometry and window), n ≥ 100, passing BH at q 0.10.
2. **Stability:** detrended net R > 0 in at least 5 of the 7 windows (long-only rules must beat the
   long-only baseline).
3. **Payout:** net-of-fee payout per challenge > 0 on the strict account D simulator, with the card's fee
   treatment.

How rule 1's baseline is formed for `full_engine` trades, whose stops are structural, is **open**: it
must be settled at stage 0 without mixing the two ruler scopes.

**Diagnostics only** (they explain; they cannot pass or fail a cell). With entries E and map A labels Y
(net R > 0): capture = share of Y bars where E enters; selection = share of E in Y, shown next to the
all-bar share of Y. Passive long gold is shown beside every result.

## 8. Search control

From G0: **zone ratio** ≥ 0.6 (share of ±1-step grid neighbors that also meet rules 1 and 3), **DSR >
0.95**, and BH surviving. The family counts every point, including infeasible ones.

Proposed in addition (stricter, needs agreement): a **whole-search rotation null** (rotate outcomes by
whole market days and rerun the complete selection, at least 200 times, reusing
`research.study.stack_staged`). A single best setting is never selected; every cell run is recorded.

## 9. Confirmation

Before the first confirmation bar is read, freeze in writing: one region, one entry stage, the rule in its
middle, pass test, start date and end condition. Proposed end condition: 100 one-at-a-time trades, within
12 months (about 8.3 a month). A cell whose observed rate cannot reach that is not frozen. One read, no
retuning. A pass is research evidence only; promotion stays with `ConfigValidator` and the owner.

## 10. Stages and gates

| Stage | Work | Gate to continue |
|---|---|---|
| 0. Readiness | resolve or exclude the remaining FM defects (§2); regenerate study inputs; Map B field inventory; contracts for earlier entry stages; rule 1 baseline; check grid legality; settle the other session's uncommitted ruler and repairs | owner sees the list; blocking items fixed |
| 1. CPU reference | replay the current numbers twice per window under the ruler | identical events and trades |
| 2. Frequency | 27 replays per window, counts only | §6 |
| 3. Scoring | maps A and B, §7, §8 | a region passes (this is the card's G2 gate) |
| 4. Confirmation | §9 | pass or fail, reported once |

**Compute.** Recorded CPU runs took 58–68 s per candidate on 4,013 M15 bars
(`docs/research/system_flow_atlas.sources.json`). A 3-month window holds about 6,000. If time grows in
proportion, 27 candidates × 7 windows take roughly 4–5.5 single-worker hours for M15, assuming the active
version runs at a similar speed (**estimate, not measured**). **No GPU work**, consistent with the card.

## 11. Owner decisions (all ACCEPTED as recommended, 2026-11-30)

| # | Decision | Accepted answer |
|---|---|---|
| D1 | Base version | the active version, as the ruler records it, frozen by file hash at stage 0 |
| D2 | May an earlier lifecycle stage be an entry? | yes, each as a new hypothesis with its own contract |
| D3 | Round 1 numbers and levels | the three in §4 |
| D4 | Confirmation data | new bars after this study's freeze; leave the sealed holdouts alone |
| D5 | Pass floor and forward test | keep G0's n ≥ 100 and a 12-month limit; state the +0.29R power limit |
| D6 | Reopen the "not searching CRT thresholds now" decision (§2) | yes, for stage 2 counts only; decide on scoring after the counts |

## 12. Not in scope

Production config, promotion, live wiring, exit-rule research, new FM definitions, GPU work, other
instruments.
