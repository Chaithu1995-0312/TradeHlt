# Structural defects S-1 and S-2: forward-only pre-registration

Registered 2026-11-13, before any forward bar exists. Point-in-time record, not a living doc. Research authority only: a pass earns a sealed contract and shadow measurement, never production weight (CLAUDE.md §6.5). No sealed `MC-*` contract exists (mt00/mt01 unrun); this is a pre-declaration. Builds on the structural review logged in `assistant_project.md` (2026-11-13) and `gross_r_equation_design.md`.

## The two defects (source-verified; effect on gross R NOT measured)

Notation: d = +1 LONG / -1 SHORT, E = entry level (approval-bar close), SL = initial stop (sweep wick -/+ 0.2 ATR_a), R0 = d(E - SL), O_D = open of the founding displacement candle, X = exit level.

| Id | Defect | Where |
|---|---|---|
| S-1 | The post-entry structural exit fires when `d(C_t - O_D) < 0` (a close beyond O_D against the trade). O_D is unrelated to R0 and to SL, so the exit is a second, variable stop: entry-to-O_D distance `m = d(E - O_D)/R0` was +0.78, +0.12, +2.88, +0.00, +0.41 on the five opened trades of the Aug 7 to Nov 6 2026 XAUUSD run (four inside the 1R stop; CRT-0003's is beyond its stop and can never fire). Sweep-wick stop, expansion guard and structural exit use two different invalidation structures. | `crt_engine_v2.py` `_displacement_origin_kill` 3588-3613, `advance_position` 4103-4152; `stop_price` 2802 |
| S-2 | Nothing at build time checks that E is on the valid side of O_D. If `m < 0` the next bar's close is likely to fire the exit at once: the trade is dead on arrival (Codex reports the Sep 1 LONG at m = -2.6 and a -0.3068R structural exit one bar after entry). | `build_trade` 2938-3090 has no `m` check |

## Arms (all four evaluated on the same setups; the walker is the canonical CRT exit walker)

| Arm | Entry | Structural exit |
|---|---|---|
| CONTROL | current: no `m` check | current: close beyond O_D (`displacement_origin_kill_enabled: true`) |
| S2 | refuse a plan when `m < 0` (reason `entry_beyond_displacement_origin`); threshold fixed at 0 by definition ("entry on the valid side of the level"), **not fitted** | current |
| S1 | current | **single invalidation level**: structural exit off (`displacement_origin_kill_enabled: false`), the sweep-wick stop is the only invalidation (hard SL and TP2 unchanged) |
| S1+S2 | refuse when `m < 0` | structural exit off |

Declared on purpose: no buffer grid (Codex's 0.5R buffer is a fit on 52 plans and is **not** an arm here), no other threshold, no per-side selection.

## Amendment 1 (2026-11-13, before any forward bar exists)

- **S-2 is an optional flag, by user decision:** `backtest.entry_origin_margin_min` (absent everywhere except the S2 arm). It replaces the "refusal in every config" build, so the CONTROL and the active config are byte-untouched. Arms are config versions: CONTROL = `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11` (active, unchanged); S2 = `v2_htfcrt_structural_s2_2026_11` (active + `entry_origin_margin_min: 0.0`); S1 = `v2_htfcrt_structural_s1_2026_11` (active + `displacement_origin_kill_enabled: false`).
- **S1+S2 is dropped:** the margin has no meaning once the structural exit is off.
- **FM-303** (`entry_margin_r`) is registered in `configs/formulas/market_ontology.yaml`.
- The "implementation gate" below is satisfied for the build (code, configs, tests); the sha256 freeze of the replay script and the three config files is still to be appended as Amendment 2 before the first forward bar is scored.

## Implementation gate (must be satisfied BEFORE any forward bar is scored)

The S2 refusal does not exist in code yet, and S1 only exists as a config flag. Before scoring: (a) implement the S2 refusal additively behind a strict config key, with the default byte-identical to today (parity proven on the 6,072-bar corpus: 525 events, five plans); (b) register the four arms as inactive config versions; (c) freeze and record the sha256 of the replay script and of the four configs in an **amendment** appended to this file. An amendment made after a forward bar has been scored is invalid.

## Population and data

- **Population:** every setup that reaches `BEGIN_SOFT_CONF` with a valid price plan (entry, SL, TP2 all finite, R0 > 0) at or after 2026-11-07T00:00:00 UTC, **regardless of downstream session, Ultron or journal vetoes**. Gross replays of the control and arm exits use the canonical walker from the next M15 bar, horizon as in the control config. Reason: booked CRT trades are about 0.7 a month; valid soft-confirmations were about 4 a month on Aug 7 to Nov 6, so the counterfactual population is the only one that can reach n = 30 inside a year (about 7 months).
- **Data:** XAUUSD M15 from 2026-11-07, admitted through `corpus_store.load` with a declared clock. The corpus used so far ends 2026-11-06 21:45 UTC and holds no forward bar. The Aug-Nov 2026 and May 2024-Nov 2025 windows are spent (used by Codex's replays and the 0.5R fit) and are **not** evidence.

## Metrics and decision rule (one evaluation, no peeking)

1. Evaluate **once**, when the population holds at least **30** setups. No interim looks, no re-runs after seeing a result, no change to any frozen item.
2. Primary metric, per setup i: paired difference in **gross R** (`G = d(X - E)/R0`), arm minus control; a setup the arm refuses scores 0 for the arm. Summarise as the mean of the paired differences with a 95% bootstrap interval (10,000 resamples, fixed seed 20261113).
3. **S1 PASS** only if the lower bound of its mean paired difference is above 0. **S2 PASS** only if the lower bound is above 0 **and** the arm refused at least 3 setups. Otherwise FAIL. S1+S2 is reported, not gated.
4. FAIL closes that defect as a gross-R lever on this evidence (no threshold retune). PASS earns a sealed contract and a net-of-cost shadow measurement, not production.
5. Net R (measured round trip 0.35 USD/oz on a stop, 0.26 on a target) and the FundedNext account-D replay are reported for context only and do not gate.

## What the test can and cannot see

- With a per-setup gross R spread of about 1R, n = 30 gives a 95% interval of roughly +/-0.35R on a mean difference. It separates a gain of about +0.4R or more per setup from zero; smaller real effects will read FAIL. That limit is accepted in advance.
- S2 can only show a gain if the refused set is mostly losers; with m = 0 as the cut it may refuse very few (none of the five opened trades had m < 0). A FAIL on "fewer than 3 refused" is an informative null, not a defect-free verdict.
- S1 changes only trades that reach the structural exit. In the earlier gross replays those exits booked -0.31R, -0.12R, -0.47R, +0.08R and +0.03R; with the exit off they would run on to the stop (-1R) or the target, so S1 can lower gross R. Direction is unmeasured.
- Frequency is untouched by S1; S2 reduces it. Neither moves CRT toward 20 trades a month.

## Not used as evidence

- The five-trade margin table above (descriptive, in-sample).
- Codex's 42-combination sweep over 52 plans and its reported results for the 0.5R buffer (fitted, windows already used).
- Claude's and Codex's gross replays of the 8 off-session and 8 LONG setups (outcome-selected, in-sample).
