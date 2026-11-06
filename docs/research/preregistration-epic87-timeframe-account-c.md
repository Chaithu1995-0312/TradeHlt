# EPIC-87 pre-registration — entry/stop/target by timeframe under Account C (SEALED 2026-11-06)

| Field | Value |
|---|---|
| Status | **SEALED 2026-11-06 (user: "Yes, seal").** Contract `MC-TFRAME-ACCTC-XAUUSD-V1`; record in §11. Nothing has been measured: no strategy has been run on the corpus by this study, no holdout spent. |
| Date | 2026-11-06 |
| Ordered by | User, 2026-11-06 ("trace all time bar ranges till 1 week; find at which time range which entry, SL, TP works; record each bit of evidence; apply Account C restrictions as hard constraints; gather risk management from it") |
| Design | [`multi_timeframe_number_validation_design.md`](multi_timeframe_number_validation_design.md) §7 · implementation: [`../implementation_plan/epic87-timeframe-account-c-implementation-2026-11-06.md`](../implementation_plan/epic87-timeframe-account-c-implementation-2026-11-06.md) |
| Authority | Research only. No production config, no `ACTIVE_VERSION`, no engine change (CLAUDE.md §6.5). `economic_claims_allowed` stays false: the mt00/mt01 trust probes are unrun. |
| Prior on the outcome | Null is the base case: F-019…F-028, F-086/087, F-097 and F-106 all found no entry information on gold at M15, and Program 12 expected INSUFFICIENT at H4 and D1. |

This file is frozen when sealed (commit hash and UTC time recorded in the contract). A later change is a new dated
amendment section that does not apply to results already produced.

---

## 1. Question

On XAUUSD, **does any registered strategy, on any of M15 / H1 / H4 / D1, book positive net R under the Account C
admission rules on bars it was not selected on?** And, from the same runs, **which Account C constraint binds, and how
bad do the losing streaks and daily losses get?** The second part is descriptive and needs no pass/fail.

## 2. Data (all measured 2026-11-06)

| Item | Value |
|---|---|
| Corpus | `data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv` — 56,215 M15 bars, sha256 `878c894288ec00e28767c24370eca0700307c088b2948b5d452443f3bf6aaf94`, clock `mt5_icmarkets_xau`. Two user-reviewed parents joined; all 2,208 overlap bars byte-identical (STORY-87.3). |
| Higher timeframes | **Projected in memory** from that M15 corpus by `features.parent_candle.ParentCandleBuilder`, direct, on the fx_metals calendar (CORPUS_AUTHORITY §3). Not stored files. H1 and H4 match MT5's own bars exactly where native files exist: H4 3,093 / 3,093, H1 11,826 / 11,826 (STORY-87.2). |
| Train / exploration | M15 bars before 2026-07-05 22:00 UTC: **50,077** (2024-05-21 22:00 → 2026-07-03 16:45). |
| **Holdout (user, 2026-11-06)** | 2026-07-05 22:00 → 2026-10-06 16:45 UTC (the 6 Jul – 6 Oct trading days). Bars per timeframe: **M15 6,138 · H1 1,534 · H4 400 · D1 66.** A projected bar is in the holdout only if all of its M15 children are. |
| Touched before | The holdout was already looked at by the H1 PDL-sweep rule, the H4 lower-wick rule and the Program 12 one-month slice (2026-07-07..08-06). **Every report on it must say so.** Those rules are not re-tested here. |
| Final confirmation | 2027-01-07 → 2027-03-31, unchanged and not spent by this study. |
| Not in the grid | **M5**: `data/mt5/XAUUSD_M5.csv` has no declared clock, so it cannot load (needs the user, F-120). **W1**: 123 bars in the whole corpus and no fixed bar width; context only, no verdict. |

## 3. Cells and trials

- Cells: **17 strategies (S1…S17) × 2 directions (LONG, SHORT) × 4 timeframes = 136.** XAUUSD only.
- A **trial** is (instrument, direction, strategy, timeframe). FM labels are observation focuses of one unchanged
  strategy and share the trial. The route enforces one holdout per trial (STORY-87.4).
- A cell whose strategy raises on missing inputs is reported `INCOMPLETE_STRATEGY_INPUTS` with the error counts. It is
  never dropped, and never counted as "no trades".

## 4. The trade object

Entry at the decision bar's close; each strategy's own stop and target; **TP2 is the only target** (user rule,
2026-10-29), full position, SL first on a same-bar tie, walked with `multi_tp_walk`, measured component cost
(SEM-015), configured trade TTL (currently none: positions run to the stop, the target or the window end), fixed
account budget with no compounding. A stop the risk floor widened is recorded next to the strategy's own stop.
Pending (limit) entries are refused, not assumed filled. The route's sizing, cost, tax and journal authorities are
the existing ones; none is re-implemented.

## 5. Account C as hard constraints

Read from `capital_management.accounts.C` at run time, never copied. Today: capital ₹5,04,000; 10% invested per
trade; `max_sl_fraction_of_trade` 0.15 so a full stop is 1.5% of capital as a budget; minimum net target 0.15 of the
trade after costs and tax; `max_daily_loss_pct` 4.5; `max_portfolio_risk_pct` 1.5 (one full-size trade open).

Applied at admission, in UltronRiskGate's order and comparisons (STORY-87.5): the day's booked losses (UTC date of the
decision bar, pre-tax, wins do not offset) refuse a trade once they have **reached** the cap; open risk plus the
trade's risk refuses above the portfolio cap; then the minimum-net-target and sizing checks. Every refusal is
recorded with the limit that refused it and the values the gate measured (STORY-87.6).

**Measured, not changed:** a full stop books 1.38% of capital pre-tax, so after three stops the day is at 4.14% (< 4.5%),
the gate admits a fourth, and the day can end at **5.52%** — above FundedNext's 5% daily limit, which the config says
no code enforces. The config comment's "3 full losses" assumes the gate stops at three.

**DECIDED 2026-11-06 (user: "Next trade possible loss"):** the study adds a look-ahead. A trade is also refused when the
day's booked losses plus this trade's full-stop budget (`trade_risk_pct`, 1.5% for Account C, an upper bound on a
stop's booked 1.38%) would pass the daily cap: `daily_loss + trade_risk > max_daily_loss_pct` → refusal reason
`next_trade_loss_limit`. With Account C that is at most 3 stops a day, ending at 4.14% (< 4.5% cap < FundedNext 5%).
It runs in the study only (`make_journal(..., next_trade_loss_lookahead=True)` from `execute_request`); UltronRiskGate,
the live/paper callers and the active config are untouched. Each report records the switch in `account_limits`, and
every attempt records `potential_loss_pct`. A gap through a stop can still book more than the budget; those days are
counted as `days_booked_over_cap`, not hidden. Checked at the 3-stop boundary by `tests/test_account_limits.py`.

## 6. Procedure

1. **Exploration.** One `account_backtest` per cell on the train window (touches the route ledger for that trial).
   Slices before any full run (D: space; the user's rule). Record trades, refusals, R, and the evidence rows.
2. **Advance rule (ACCEPTED 2026-11-06, user: "Almost 5 cells acceptable"):** a cell advances only if, on the train
   window, it booked **≥ 30** trades and its mean net R is **> 0**. At most **K = 5** cells advance, ranked by train
   mean net R. Ties break by more trades. "Almost 5" is read as *up to* 5, never more; fewer (including none) is fine.
3. **Holdout.** One shot per advancing trial through the route. The verdict is the route's existing pre-registered
   rule: ≥ 30 trades **and** a 95% bootstrap lower bound on mean net R > 0 (2,000 resamples, seed 20261101).
4. **Report** every cell, advancing or not, with its evidence file. Cells that did not advance get no holdout and no
   claim.

## 7. Multiplicity, controls, and what a pass would mean

- **False-pass budget.** The holdout CI is one-sided at ~2.5%. With K advancing cells the expected number of false
  PASSes is about K × 0.025 (0.125 for K = 5). A report must show the number of PASSes against that budget; one PASS
  among five is not evidence on its own.
- **Controls.** The route already reports a passive buy-and-hold comparison (FM-153) for every study. Program 12 §6
  also requires **random-entry (100 seeds)** and **every-bar same-side** controls matched on direction, entry count,
  holding length and R geometry. **BUILT 2026-11-06 (STORY-87.11, `src/research/route_controls.py`)**, reusing Program 12's
  `timeframe_ladder.controls` (seeds 20261005 + i, i = 0…99; passive close-to-close drift in R, no stop/target/cost).
  Every study report carries `controls`: the cell's mean net R and its mean passive drift over the same entries; the
  random-entry mean, 5th/95th percentile and the cell's percentile among the 100 seed means; and the every-bar
  same-side mean R at the cell's median holding length and median stop share of price. The random draw and the
  every-bar entries are confined to the evaluated window, so a holdout control never reads the training bars. A cell
  with no trades is `NO_TRADES`, a window too short is `UNAVAILABLE` with the reason; never a zero. The controls are
  written into `report.json` and `evidence.jsonl` (one `controls` row per study) and the risk summary.
  **ACCEPTED 2026-11-06 (user: "1 yes"):** a holdout PASS is read as rung-1 information only if the
  cell's percentile among the random-entry means is > 95 (Program 12's rule) **and** its mean net R exceeds the
  every-bar same-side mean. The route's own holdout verdict is not changed. The controls are gross of cost and the
  cell's figure is net, so this is conservative against the strategy. Gold's drift beat earlier rules, and a single
  random draw is too noisy to gate on (F-084).
- **A PASS means:** information at Authority-Ladder rung 1 on a touched window. It earns no sizing, fusion or
  production weight (§6.5), and `economic_claims_allowed` stays false.
- **Risk outputs** (binding constraints, losing streaks, days stopped by the cap, days over the cap, stop distance as a
  share of price) are information only. None becomes a rule until it holds on data it was not read from.

## 8. Blockers before sealing

| # | Blocker | Owner |
|---|---|---|
| B1 | RESOLVED 2026-11-06: controls built (STORY-87.11) and the §7 gating rule accepted by the user. | closed |
| B2 | RESOLVED 2026-11-06: advance rule accepted, K up to 5. | closed |
| B3 | RESOLVED 2026-11-06 by a hard data constraint (§10): M5 has no terminal data on the holdout window and no declared clock, so M5 stays out; W1 stays out. | closed |
| B4 | RESOLVED 2026-11-06: next-trade-loss look-ahead built (§5). | closed |
| B5 | RESOLVED 2026-11-06: contract id `MC-TFRAME-ACCTC-XAUUSD-V1` and the frozen code commit are recorded in §11 and in the contract. | closed |

## 10. Hard constraint: only what the MT5 terminal shared (user, 2026-11-06)

User words: "Hard constraint for mt5 terminal data. As it is sharing past x months." Read as: the study may use only
bars the MT5 terminal actually shared; nothing is fetched, filled, or extrapolated past that history. **Measured
2026-11-06 (`data/mt5/XAUUSD_M5.csv`, 52,198 rows):** M5 runs 2025-10-06 01:00 → 2026-07-02 05:25, so it ends before
the holdout (2026-07-05 22:00 → 2026-10-06) and has no `clock_id`. M5 therefore cannot be run or held out, and it
stays out. M15 (joined, 56,215 rows, 2024-05-22 → 2026-10-06) and its H1/H4/D1 projections are inside the terminal's
shared history. **CONFIRMED 2026-11-06 (user):** "x months means mt5 terminal will share values of coins data for x
months" - the terminal serves only a limited number of past months of an instrument's data, so that history is the hard
limit. The user did not state the number x; it is **UNKNOWN** and is not assumed. Measured spans differ by timeframe
(XAUUSD M5 about 9 months; the joined M15 corpus about 29 months from two pulls), so every cell must name the bars it
used. Nothing is fetched, filled or extrapolated past what was shared; a longer window means a new terminal pull and
its own corpus identity and clock declaration.

## 9. Decisions (history of §9)

Asked 2026-11-06 and answered the same day: (1) advance rule and K ≤ 5: **accepted**; (2) Account C overshoot:
**look-ahead on the next trade's possible loss**; (3) M5: **out** (§10); (4) controls first: **built**. The original
questions:

1. Is the §6 advance rule (≥ 30 train trades, train mean net R > 0, top K = 5) acceptable, or different?
2. Account C overshoot: leave the gate as is and count the over-cap days (current behaviour), or add a look-ahead
   check on the next trade's full-stop loss? (A gate change is an active-config/authority decision, not done here.)
3. M5: declare its clock, or leave M5 out.
4. Build the two missing controls (B1) before the exploration runs, as recommended.

## 11. Sealing record (2026-11-06)

| Item | Value |
|---|---|
| Ordered by | User, 2026-11-06: "Yes, seal" |
| Contract | `configs/research/measurement_contracts/instances/MC-TFRAME-ACCTC-XAUUSD-V1.json` (schema 1.0.0) |
| Frozen code | git `d264ea54096e99e552db56fc3ececb983db4cdcd` (the commit before the sealing commit). The working tree at sealing also carried another session's uncommitted edits to `src/core/position_sizing.py` and `src/features/registry/__init__.py`; the route binds every run to the hashes of the tree it actually ran on, so a run on a changed tree is refused. |
| This document | Its sha256 is recorded in the contract (a file cannot hold its own hash). Any later change is a new dated amendment section below that does not apply to results already produced. |
| Corpus | `sha256:878c894288ec00e28767c24370eca0700307c088b2948b5d452443f3bf6aaf94`, 56,215 bars |
| Sealed before | any exploration run, any holdout claim, or any result of this study was read |
| Trust status | `mt00` UNRUN, `mt01` UNRUN, `economic_claims_allowed` false |
| Order of work | Sealing commit → plans are prepared **after** it (the contract file lives under `configs/`, which the route hashes, so a plan made earlier would be refused as "source changed") → exploration slices on the train window → advance rule (§6) → one holdout shot per advancing trial |

### Amendments

None.
