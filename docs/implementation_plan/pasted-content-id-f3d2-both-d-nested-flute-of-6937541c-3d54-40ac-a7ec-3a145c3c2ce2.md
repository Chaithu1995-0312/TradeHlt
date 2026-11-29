# Plan — next step after the winner decode: what happens AFTER entry (design first)

> The earlier plan in this file (stack_staged_tree pre-run fixes, 26 Nov) is done: the fixes are in and
> the re-runs found 0 passes. This file now holds the next design.

## Context (what we now know, all on training windows only, scratch checks of 26–27 Nov)
- Selection keeps the winners. Track A's kept groups cover all 1,083 M15 CRT trades. They raise the
  winner rate from 0.348 to 0.401, but no more than chance does, so 0 groups pass.
- The CRT pool reaches 2R at about the random rate: 0.348 for CRT, 0.332 for every-bar entries.
- Account D's own checks ($90 stop, $90 minimum net) pass 1,446 of 1,458 trades. Passing them says
  nothing about winning: the passers win 33% and average +0.011R.
- For the 670 long passers I built 11 relative measures at entry: stop/ATR, bar range, close in bar,
  wick, body, volume vs the usual for that time of day, prior-day position, distance from the 20-bar
  high and low, 24h move, and session. None separates winners from losers: every third's win rate is
  between 0.27 and 0.37, with an error of ±0.03.
- So at the entry bar, winners look exactly like losers. Whatever decides the trade happens after entry.
  30% of M15 trades are "stopped first, then reached 2R", so the path after entry is where the money
  is lost.

## Question this step answers
1. Do the first k bars after entry separate the trades that will reach 2R from the ones that won't?
2. If they do, does a fixed early-exit rule that only looks at those k bars raise the net R per trade
   and the account-D payout? It must beat both the same rule applied to random entries and a rotation
   null.

This is a **management (exit) question, not an entry filter**. An entry filter on these measures was
just shown not to work.

## Steps

**S1 — Measure the path after entry (descriptive, read-only, no repo change)**
- Population:
  - the V4 Track A CRT trades from the 7 train windows: M15 and H1, both directions, about 1,458;
  - the every-bar control from the same frames (`every_bar_M15/H1`), sampled to 20,000 trades per
    timeframe.
- At k = 1, 2, 4, 8 bars after entry, record:
  - MFE_R and MAE_R so far, via the canonical `level_touches` (`forward_walk.py`) with
    `max_forward=k`; no new bar loop;
  - the close at bar k in R.
  - These use only bars ≤ k (point-in-time at the decision bar).
- Output: P(reach 2R | state at bar k), for CRT and every-bar side by side. Also the "stopped first"
  share for every-bar trades, which closes the open question from 26 Nov.
- Done when there is a table per k showing whether any early state shifts P(2R) by more than ±2
  errors, for CRT as well as for every-bar.
- **Stop gate:** if no early state separates the trades by more than 2 errors, stop here. Record it as
  a null finding and do not go to S2.

**S2 — Register a small set of exit rules (only if S1 shows a separation)**
- Write at most 6 rules before measuring them (E-001 pre-registration). For example: "exit at the
  close of bar k if close_R ≤ −c", with k ∈ {1, 2, 4} and c ∈ {0.25, 0.5}, and the target still 2R.
  The values come from S1's table and are frozen before S3.
- Check first: can `walk_prices` (`forward_walk.py:198`) or `walk_crt` (`crt_exit_walk.py:74`) already
  express an exit at the close of bar k?
  - If yes, reuse it.
  - If not, the rule becomes a new FM in the registry plus a version bump (no new flags, per the
    user's rule), going through `REPOSITORY_CONSTRUCTION_PROTOCOL.md`. That is a separate
    authorized change.

**S3 — Test on the training windows**
- Run each rule on the CRT pool and on every-bar entries.
- The score is the per-trade net R gain over the plain sl_first 2R walk, with day clusters.
- Pass bar: the same whole-family rotation null (200 rotations) and the window rule already used
  for F-140/F-141.
- Also put the passing rule through account D's payout path (`core.firm_rules` phase 1 → phase 2 →
  funded, $20 minimum withdrawal).
- Done when there is a pass/fail per rule plus payout numbers. A rule that only helps every-bar
  entries is still useful, but it is recorded as an exit rule with no CRT edge.

**S4 — Holdout, one shot (only after owner approval)**
- Use the sealed 2026-08-21..2026-11-20 holdout once, for the single best pre-registered rule.

## Constraints kept
- XAUUSD only.
- Study runs cover the W1–M15 stack frames.
- Measure on a slice first (window 1), then all 7 train windows.
- No full-corpus runs that fill D:.
- No production authority; the active config is untouched.
- `venv/Scripts/python.exe` only.
- Nothing is committed unless the user asks.

## Owner decisions needed before S1 starts
- Is the k grid {1, 2, 4, 8} bars right, given M15 for 2–8 bars is 30 min to 2 h?
- Should the every-bar control be included? It doubles the cost but tells a CRT edge apart from a
  general exit effect. Recommended: yes.

## Verification
- S1 is a scratch script. Sanity checks:
  - k = horizon reproduces the existing labels (WINNER / STOPPED_FIRST counts: M15 377/328);
  - the every-bar 2R rate matches 0.332.
- S2/S3 code, if any, gets its own impact manifest, synthetic tests (with the time of each test class
  recorded) and the construction-protocol completion check.
