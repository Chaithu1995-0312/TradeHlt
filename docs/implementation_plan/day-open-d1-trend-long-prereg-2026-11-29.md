# Pre-registration: long at the day open in a D1 uptrend, D1-sized exit, swap-matched control (DOT-20261129)

Status: **ONE-SHOT TEST RUN 2026-11-29: FAIL (results §10).** Owner approved §7 unchanged before the run.

Owner 2026-11-29, after F-146: "a pre-registered test of the day-open long in a daily uptrend, with an
exit sized to the daily range and a random comparison that pays the same swap". XAUUSD only; no
production authority; the sealed holdout 2026-08-21..2026-11-20 is not read.

## 1. Where the idea came from (and why that matters)

- The lead is a **reference row of F-146, not a test**.
- Being long at the first M15 bar of the market day when the last completed D1 closed above its
  SMA50 made +0.145R net per trade (n 315), +0.207R over every-bar long, p 0.016. That was on the 7
  V4 train windows (2024-11-21..2026-08-19), with an M15-ATR exit.
- It was **seen on those windows**, so re-testing it there is not a test. Train-window numbers under
  the new exit are reported only as description (§5).
- The confirmatory test runs **once** on bars that this rule family has never touched:
  **2023-07..2024-11-19**, the corpus before the train freeze (§3).

**Two flaws in the F-146 comparison that this design removes**

| flaw | fix |
|---|---|
| The every-bar baseline included pre-rollover longs (20–21 UTC) that pay 0.34–0.45R of swap, which flattered any day-open entry. | The control here enters at **the same bar of the day** with **the same exit** and horizon, so it crosses the same rollovers and pays the same swap schedule. |
| The M15-ATR exit (stop of about $3–5) is tiny for a daily-scale effect. | The stop and target here are sized to the D1 range. |

## 2. Rule (frozen once approved)

**Market day:** the 17:00 America/New_York calendar (`features.market_calendar.calendar_for_instrument("XAUUSD")`,
the same buckets as the stack frames).

**Entry bar:** the first M15 bar of each market day, by its UTC stamp, i.e. 22:00 UTC in summer and
23:00 UTC in winter. The entry is long at its close.

**Trend on:** the last completed D1 bar's close is above SMA50 of D1 closes.
- `research.resample` builds the D1 bars and `research.indicators.sma` computes SMA50.
- "Completed" means the D1 bar's availability (the next D1 bar's start) is at or before the entry
  bar's close, the same point-in-time rule as `buy_the_dip_probe.py`.

**Exit (D1-sized):**
- stop = entry − 1.0 × ATR14 of completed D1 bars (`research.indicators.atr`);
- target TP2 = entry + 2 × that risk;
- the `sl_first` arm (resting stop, real high/low, stop first on a spanning bar, a gap fills at the
  open);
- horizon **480 M15 bars** (about 5 market days); a trade still open at the horizon is closed at
  that bar's close.

**How it is built (no new bar loop):**
- `research.state_entry.walk.walk_all` with `GEOM_FIXED_ATR`.
- Each `EntryUnit` carries the D1 ATR as `engine_atr`. `unit_levels` already uses `engine_atr` in
  place of the M15 ATR, and the geometry's multiples (stop 1.0, TP2 2.0, no partial) come from the
  active config via `stack_walk.geometry()`.
- Costs: `stack_walk.cost_model("XAUUSD")`, the active measured cost, with overnight swap charged
  per rollover crossed (`walk.swap_nights`).

## 3. Data

- Corpus `data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv` (sha256 `af115c90…`, UTC), which
  starts 2023-05-01.
- **Test period** (one shot): entries whose market day starts on or after the first day with 50
  completed D1 bars (about 2023-07-12). Each trade's horizon must end before 2024-11-21, the train
  freeze start, so the last entries fall about 5 market days before that date.
- **Description period** (already seen): the 7 V4 train windows, 2024-11-21..2026-08-19, with
  horizons ending before the holdout.
- The holdout is never read.

## 4. Test (one primary comparison)

**Rows:** one long per market day at the entry bar, every day of the test period, each walked with
the §2 exit.
- Treated: trend-on days.
- **Swap-matched control:** trend-off days. They have the same bar of the day, exit, horizon and
  swap schedule.

**Primary statistic:** D = mean net R (treated) − mean net R (control).

**Null:**
- 1,000 circular rotations of the trend-on flag across market days, each shifted by at least 20
  market days, seed 20261129.
- This keeps trend persistence and the outcome series intact and breaks only their alignment.
- p = (1 + #{rotations with D_null ≥ D}) / 1,001, one-sided.

**PASS needs all of:**
1. p ≤ 0.05;
2. the treated mean net R > 0;
3. taken one trade at a time (no new entry before the previous exit), the treated mean net R > 0.

**Account check** (reported whatever the verdict):
- one trade at a time, with P/L = net R × $90 / (1 + cost_r), as in `stack_search.payout_trades`;
- `core.firm_rules.payout_goal` for account D;
- treated next to control.

**Goal bar:** a PASS is worth a holdout request only if the treated one-trade-at-a-time net is about
+0.19R per trade or more, and the account path is clearly better than the control's.

**Reported, not tested:**
- the control's own mean and the all-days mean;
- the share of exits at the target, at the stop and at the horizon;
- the mean nights held and the swap cost in R;
- results by calendar half-year;
- the mirror image: short on D1-downtrend days against the other days.

## 5. Description on the train windows (no verdict)

The same rows, exit and statistic are computed on the 7 train windows and reported. That shows
whether the F-146 lead survives the D1-sized exit and the swap-matched control on the bars where it
was found. It cannot pass or fail anything.

## 6. Power (known before the run)

- The test period has about 340 market days; about 60% will be trend-on (2023–24 gold mostly rose).
- That gives roughly 200 treated and 140 control days.
- With per-trade spread near 1.2R, the standard error of D is about 0.13R. So a true +0.2R gap
  would be found only about half the time.
- **A FAIL here is weak evidence against the idea; a PASS is meaningful.**

## 7. Owner decisions needed

1. **Test period:** use 2023-07..2024-11-19 (unseen for this rule family; F-144 spent it only for
   swing rules) as the one-shot test, with the train windows as description only? The alternative is
   to spend the sealed holdout now, which is not recommended: one shot, and it is the last unseen
   data.
2. **Horizon:** 480 M15 bars (about 5 market days)? A 2× D1-ATR target usually needs more than one
   day.
3. Approve the single primary comparison (trend-on vs trend-off at the same bar) and its rotation
   null as written.

## 8. Implementation

- A tracked one-shot probe, `scripts/research/day_open_trend_probe.py`, built like the F-145/F-146
  probes, with a manifest of the script, commit and input sha256.
- Window-1 slice first (train, description), then the train description, then the one-shot test.

## 9. History

- 2026-11-29: drafted after F-146 was registered. Nothing measured under these rules.
- 2026-11-29: the owner approved the test period 2023-07..2024-11-19, the 480-bar horizon and the
  primary comparison unchanged. Probe `scripts/research/day_open_trend_probe.py`; it refuses a second
  `--period test` run. Runs: `results/studies/day_open_trend/20261129T070335Z-slice`, `…070403Z-train`,
  `…070428Z-test` (gitignored; numbers copied below).

## 10. Results

**Checks (all three runs)**
- Stop distance / D1 ATR = 1.000, and the walk's ATR equals the D1 ATR on every row.
- No D1 bar is read before its availability.
- Entries are at 22:00 / 23:00 UTC.
- Test entries run 2023-07-09..2024-11-12; the last horizon ends 2024-11-20, before the train freeze.
- Train entries run 2024-11-21..2026-08-11, with horizons ending by 2026-08-19.
- The holdout is not read.

**One-shot test, 2023-07..2024-11 (the verdict)**

| long at day open | n | net R | gross R | cost R | one at a time n, net | phase-1 pass | $20 payout share |
|---|---|---|---|---|---|---|---|
| D1 uptrend (treated) | 261 | +0.123 | +0.283 | 0.160 | 65, +0.084 | 50/65 | 0.046 |
| other days (control) | 89 | +0.205 | +0.455 | 0.250 | 27, −0.254 | 0/27 | 0.000 |
| all days | 350 | +0.144 | +0.327 | 0.183 | 87, +0.044 | 62/87 | 0.356 |

- **D = −0.081R; rotation p = 0.63** (null 95% +0.40).
- Treated by half-year: 2023H2 +0.09 (n 72), 2024H1 +0.08 (96), 2024H2 +0.19 (93).
- **PASS = no:** p > 0.05. Treated one-at-a-time net +0.084 is under the +0.19R goal bar.
- Mirror reference (short on D1-downtrend days): treated −0.395R, D −0.104, p 0.72.

**Train description, 2024-11-21..2026-08-19 (seen bars; no verdict)**
- Treated: n 299, net +0.437R, one at a time 83 trades at +0.287R, phase-1 pass 66/83, $20 share
  0.530.
- Control: n 144, −0.055R.
- All days: +0.277R.
- D = +0.492R, rotation p 0.065 (null 95% +0.63, wide because trend states last weeks).
- Mirror short: treated −0.009R.

**Reading**
- On unseen 2023–24 bars the D1 trend filter adds nothing. Trend-off days did slightly better than
  trend-on days, and the train-window gap does not hold.
- What both periods share is gold's rise. A day-open long with a D1-sized exit made money on all
  days: +0.14R (test) and +0.28R (train) per trade before overlap. One trade at a time that is
  +0.04R and +0.16R, still below account D's ≈ +0.19R.
- The F-146 lead was the train period's strong uptrend seen through the trend filter, not a trend
  signal.
- 2023-07..2024-11 is now **spent for this rule family**: day-open entries with a D1 trend filter.
  The holdout is not spent.

**Limits**
- Power is low: the standard error of D is about 0.13R, so a small true effect could be missed.
- One trend rule (SMA50), one exit and one horizon.
