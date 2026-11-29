# Pre-registration: gold daily-timing-flow entries vs every-bar entry (TFE-20261129)

Status: **RUN COMPLETE 2026-11-29 (results §9).** Rules approved by the owner 2026-11-29 and frozen
before the run.
Owner chose idea 1 ("daily timing flows") on 2026-11-29 from four untested entry ideas.
Train windows only; the sealed holdout 2026-08-21..2026-11-20 is not read. No production authority.

## 1. Hypothesis

At fixed points in the day, large orders reach the gold market:
- the London open;
- the LBMA AM and PM price auctions ("fixes");
- the New York open.

If those orders push the price in a lasting way, then the direction of the hour before the event
tells us something about the next day.
- **With:** keep going in the direction of the hour before the event.
- **Fade:** bet against it.

Either way, an entry made at the event should beat an entry made at a random bar on the same day,
in the same direction and with the same exit and costs.

Why this is not a repeat of a closed test:
- ORB (opening-range breakout) was tested only at the session open with a range break.
- Session sweeps were tested only as CRT liquidity sweeps.
- Neither test used the fix times, and neither used the pre-event hour's direction as the signal.

## 2. What is reused (no new walk, no new bar loop)

**Outcomes**
- Rows: `every_bar_M15.parquet` of the 7 V4 train frames runs. These are the `stack_search` frames
  runs `20261126T124817Z-9178dc` … `20261126T125311Z-4fd014` (windows 2024-11-21..2025-02-20 through
  2026-05-21..2026-08-19).
- Each M15 bar is entered both long and short at its close and walked by
  `stack_search.every_bar_outcomes`, which uses `state_entry.walk.walk_all`. The walk settings are:
  - arm `sl_first` (`stack_walk.STACK_ARM`);
  - fixed-ATR geometry, with stop 1.0×ATR and target 2.0×ATR (TP2 only), from the active config via
    `stack_walk.geometry()`;
  - horizon 96 bars;
  - the active config's measured cost, including overnight swap.
- Columns: `entry_ts, direction, y_net, y_gross, cost_r, exit_ts`.
- Pooled over the 7 windows: 82,018 rows, mean net R long −0.090 and short −0.116, with 33.3% of
  entries winning gross and an average cost of 0.090R. This was read on 2026-11-29 to fix the baseline
  scale; no candidate has been measured.
- A timing entry is a **subset of these rows**. So the every-bar comparison uses exactly the same
  walk, geometry, cost and window.

**Pre-event direction**
- Taken from M15 closes from `corpus_store.load`, on the same corpus the frames runs used.

**Test pieces**
- From F-140 and F-141:
  - excess over the every-bar mean of the same window and direction;
  - `stack_search._cluster_test` (day clusters, Student t);
  - `_window_rule`;
  - one trade at a time (`one_at_a_time`);
  - the rotation null of `stack_staged` (`NULL_ROTATIONS = 200`, partner at least 5 days away).
- Payout: `core.firm_rules.payout_goal` for account D, with a $90 stop budget per trade, as in
  `stack_search._payout_row`.

## 3. Clock

- Corpus timestamps are UTC (F-120, clock contract). Each M15 row is stamped with its bar's open
  time; the entry is at that bar's close, i.e. stamp + 15 min.
- Each event is set in its own city's time, and DST comes from the IANA zone (`zoneinfo`):
  - `Europe/London` for the London events;
  - `America/New_York` for the New York event.
- London and New York change clocks on different dates. Converting each event separately keeps it
  right during the 2–3 weeks each spring and autumn when the offset between the two cities is
  different.
- The event bar is the M15 bar that **ends** at the event time T. The entry is at its close, T.
- The direction signal uses only closes at or before T, so nothing after the entry is used.
- A day counts only if the event bar and the bar ending at T−60 min both exist. Holidays, early
  closes and gaps are skipped and counted, never filled.

## 4. Frozen rules (6 variants, one family)

**Events** (local time of the named zone):

| id | event | time | zone |
|---|---|---|---|
| LO | London open | 08:00 | Europe/London |
| AM | LBMA gold AM auction | 10:30 | Europe/London |
| PM | LBMA gold PM auction | 15:00 | Europe/London |

The New York cash open (09:30 America/New_York) is left out of this family on purpose. It falls
inside the London afternoon and, in most weeks, within 30 minutes of the PM fix, so it would
largely re-test PM. The US 08:30 data releases belong to idea 2.

**Signal:** pre = close(T) − close(T − 60 min). Days where pre = 0 are skipped.

**Variants** (event × mode = 6):

| variant | direction |
|---|---|
| `<event>_WITH` | long if pre > 0, short if pre < 0 |
| `<event>_FADE` | the opposite |

At most one entry per event per trading day, at the close of the event bar. Its outcome is the
every-bar row with the same `entry_ts` and direction.

**Score:**
- excess = y_net − the mean y_net of every-bar rows in the same window and direction;
- tested with `_cluster_test`, needing n ≥ 30 and at least 20 days.

**A variant PASSES only if all of these hold:**
1. its excess mean is positive;
2. its p is at or under the null bar;
3. it meets `_window_rule`: at least 5 entries in at least 3 windows, and excess > 0 in at least 2/3
   of those windows;
4. taken one trade at a time (no new entry before the previous exit), its excess is still positive
   with plain p ≤ the null bar.

**Null bar:**
- 200 rotations (seed 20261129) of the every-bar outcomes within window and direction, with each
  partner at least 5 days of wall clock away.
- Each rotation re-scores all 6 variants on the same entry times and directions.
- The bar is the 10% quantile of the null's smallest positive-mean p over the 6 variants.

**Account check** (reported for every variant, pass or fail):
- one trade at a time, P/L = net R × $90;
- `payout_goal` for account D: phase 1 pass, phase 2 pass, first $20 payout;
- reported next to the every-bar baseline under the same rule.

## 5. What "worth pursuing" means for the goal

- Beating every-bar is needed, but it is not enough.
- Every-bar is about −0.10R net per trade, and account D needs about +0.19R net per trade
  (`project_post_entry_exits_closed_null`). So a variant that matters must clear roughly +0.29R of
  excess.
- With n of about 450 entries, the standard error is about 0.06R, so that much excess is about 5
  standard errors and easy to see if it is real.
- A variant that passes but stays below about +0.19R absolute is recorded as "real but not
  tradeable for D".
- Only a variant that passes **and** clears the account check goes to the owner for the one-shot
  holdout.

## 6. Owner decisions needed before the run

1. Approve the 3 events, 2 modes and the 60-minute signal, or change them now (§4). After approval
   they are frozen.
2. **Timeframe-stack rule** (`feedback_timeframe_stack_mandatory_no_partial`): this hypothesis has
   no higher-timeframe context, so the run reads M15 rows only. W1/D1/H4/H1 frames exist for every
   window but are not used. Does this count as compliant, or should an H1-trigger version be added?
   An H1 version at the same events would only work for PM, the one that falls on the hour.
3. Run location: a new `scripts/research/timing_flow_entry.py` (registered, with synthetic tests
   and a construction-protocol manifest), or a scratch script first. The recommendation is the
   scratch script on window 1, then all 7, with the registered script only if something passes.

## 7. Limits (known before the run)

- The fixes are electronic auctions lasting about 15–30 minutes, so an M15 close at T is only the
  start of the auction. Fading the auction's own move after it ends is not tested.
- There is one exit object (1×ATR stop, 2×ATR target, 96 bars) and one signal length (60 minutes).
- The every-bar baseline includes the event bars themselves (about 1% of rows), so the excess is
  slightly diluted.
- XAUUSD only; train only.

## 8. History

- 2026-11-29: drafted after the owner picked idea 1. Baseline scale read from the V4 every-bar rows;
  no variant measured.
- 2026-11-29: the owner approved the §4 rules unchanged and ruled on the two other §6 questions:
  - stack rule: M15 only is accepted for this hypothesis, which has no higher-timeframe context;
  - run location: a throwaway script is fine but must be tracked.

  The probe is `scripts/research/timing_flow_entry_probe.py`. Each run writes a manifest with the
  script's sha256, the git commit and the sha256 of every input. The run outputs sit under the
  gitignored `results/studies/timing_flow_entry/`, so the numbers below are copied here to keep them
  tracked.

## 9. Results (train windows only; holdout not read)

**Runs**
- Window-1 slice: `20261129T044047Z-w1`.
- Full run: `20261129T044115Z-w1to7` (6m22s), script sha256 recorded in its manifest.
- Corpus sha256 `af115c90…` matches the frames runs. Every entry stamp is a corpus bar, and every
  selected entry has its every-bar row.

**Sanity checks (all pass)**
- Pooled baseline net R: long −0.090, short −0.116, the same as read when the design was drafted.
- Days with each event bar: LO 447, AM 447, PM 448. The days without one (96–97) are local days with
  only Sunday-evening or holiday bars. One PM day had no bar at T−60. No day had a flat signal.
- DST check: LO entries sit at 06:45 UTC in summer (249 entries) and 07:45 UTC in winter (198
  entries). Each is the bar ending at 08:00 London.

**Null:** 200 rotations, seed 20261129, 0 infeasible. The best positive-mean p over the 6 variants
has these quantiles: 5% 0.016, **10% (the bar) 0.040**, 50% 0.22.

**Results by variant**

| variant | n | net R | excess R | p | window rule | one at a time: n, net R | phase-1 pass paths | $20 payout share | PASS |
|---|---|---|---|---|---|---|---|---|---|
| LO_WITH | 447 | +0.047 | +0.152 | 0.028 | yes | 447, +0.047 | 246/447 | 0.293 | **yes** |
| LO_FADE | 447 | −0.176 | −0.075 | 0.25 | no | 447, −0.176 | 125 | 0.043 | no |
| AM_WITH | 447 | −0.229 | −0.128 | 0.047 | no | 447, −0.229 | 102 | 0.000 | no |
| AM_FADE | 447 | −0.096 | +0.010 | 0.88 | no | 447, −0.096 | 189 | 0.107 | no |
| PM_WITH | 447 | −0.034 | +0.064 | 0.35 | no | 447, −0.034 | 178 | 0.190 | no |
| PM_FADE | 447 | −0.100 | +0.009 | 0.89 | no | 446, −0.104 | 197 | 0.027 | no |

**Every-bar comparison under the same one-trade-at-a-time and payout rule**
- Long: net −0.051R; phase-1 pass 188/448; $20 payout share 0.071.
- Short: net −0.099R; phase-1 pass 135/449; $20 payout share 0.038.

**LO_WITH by window**

| window | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| excess R | +0.34 | +0.42 | +0.09 | +0.23 | −0.03 | −0.02 | +0.03 |
| n | 64 | 62 | 66 | 66 | 64 | 62 | 63 |

- The windows run in date order: 1 starts 2024-11, 4 ends 2025-11, 7 ends 2026-08.
- LO_WITH is the same for longs and shorts: excess +0.156 vs +0.147.
- It wins 37.1% gross, against about 33% for every-bar.
- None of its payout paths breached.

**Reading (against §5)**
- LO_WITH meets every pre-registered pass condition.
- Pass condition only. It is not a strategy for D:
  - Its net is +0.047R per trade, far below the about +0.19R that D needs.
  - Its edge sits in windows 1–4 (Nov 2024 – Nov 2025) and is about 0 in the three most recent
    windows (Nov 2025 – Aug 2026).
  - Its p of 0.028 is only just inside a bar that the null's best variant reaches 10% of the time.
- So, by §5, it is "real-looking but not tradeable for D", and it does not go to the holdout.
- Following the London-open hour's direction gave a better trade than a random bar in 2024–25. That
  has not been true in 2026.
- The fix-time variants (AM, PM) show nothing.
- PM_WITH's window-1 lead (+0.44R excess) shrank to +0.06R over the 7 windows, which is a reminder of
  how noisy one window is.

**Limits:**
- one signal length and one exit object;
- no fading after the auctions end;
- train only.
