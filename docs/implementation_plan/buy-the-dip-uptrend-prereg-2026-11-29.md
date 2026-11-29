# Pre-registration: buying dips in gold's uptrend vs every-bar long (BTD-20261129)

Status: **RUN COMPLETE 2026-11-29 (results §9).** Rules approved by the owner 2026-11-29 and frozen
before the run.

Owner chose idea 4 ("buying dips in the uptrend") on 2026-11-29, right after F-145. Constraints:
- train windows only;
- the sealed holdout 2026-08-21..2026-11-20 is not read;
- XAUUSD only;
- no production authority.

## 1. Hypothesis

**Why gold.** Gold's long rise is the one consistent directional fact on record:
- `project_range_thesis_drift_not_structure`;
- the H8 feature turned out to be drift (`project_h8_selected_feature_drift`);
- F-144 found up legs larger than down legs.

**The idea.** When the higher-timeframe trend is up, a pullback is a cheaper long entry than an
average bar. Buyers who missed the move step in on the dip, so the dip tends to resolve upward.

**What would show it.** A long entered on a dip inside an uptrend reaches its 2R target more often
than a long entered on a random bar of the same window.

**The trend-only reference.** Gold's rise alone could make every long look good. The reference
"every bar while the trend filter is on" therefore separates the two effects:
- if the dip rows beat the trend-only rows, the dip adds something;
- if they only beat every-bar long, the gain is the trend filter alone.

## 2. What is reused (no new walk, no new bar loop)

**Outcomes** — the `every_bar_M15.parquet` **long** rows of the same 7 V4 `stack_search` frames
runs as F-145:
- the `sl_first` arm;
- fixed-ATR geometry: stop 1.0×ATR, TP2 2.0×ATR;
- a 96-bar horizon;
- the active config's cost, overnight swap included.

A dip entry is a subset of these rows, so the comparison shares the walk, cost and window.

**Pooled every-bar long** (read 2026-11-29 for F-145): −0.090R net per trade.

**Higher timeframes**
- D1 and W1 bars come from `research.resample.resample` of the same corpus. They use the market
  calendar from `features.market_calendar.calendar_for_instrument("XAUUSD")`: the day closes 17:00
  America/New_York, the same buckets the stack frames use.
- Indicators are the canonical `research.indicators.sma` and `research.indicators.atr` (period 14).
  No local formula copies.
- The probe ships as a tracked, one-shot script: `scripts/research/buy_the_dip_probe.py`, built like
  `timing_flow_entry_probe.py`, with a manifest of the script, commit and input sha256.

**Test pieces** — the same as F-145:
- excess over the same-window every-bar long mean;
- `_cluster_test` with n ≥ 30 and at least 20 days;
- `_window_rule`;
- positive one trade at a time;
- the 200-rotation null bar (10% quantile of the best positive-mean p over the family, seed
  20261129);
- `payout_goal` for account D.

## 3. Point in time

The entry is at the close of an M15 bar. It may use only:
- D1 and W1 bars **completed** before that close (the current, unfinished D1 and W1 are never read);
- the current day's M15 bars up to and including the entry bar.

## 4. Frozen rules (6 variants, one family)

**Trend filter** (read on the last completed bar):

| id | uptrend when |
|---|---|
| D | D1 close > SMA50 of D1 closes |
| W | W1 close > SMA20 of W1 closes |

**Dip measure** on each M15 bar:
- recent high = the max of the highs of the last 5 completed D1 bars and the current day's M15 highs
  so far;
- dip = (recent high − M15 close) / ATR14 of the completed D1 bars.

**Depth:** k ∈ {0.5, 1.0, 1.5} D1 ATR.

**Variants:** `{D, W} × {0.5, 1.0, 1.5}`. Each one enters long at the close of the **first** M15 bar
of a market day on which the trend filter is on and dip ≥ k. At most one entry per day. The outcome
is that bar's every-bar long row.

**Score:** excess = y_net − the window's every-bar long mean.

**A variant PASSES only if all of these hold:**
1. its excess mean is positive;
2. its clustered p is at or under the null bar;
3. it meets the window rule;
4. it is still positive with p under the bar one trade at a time.

**Null bar:** 200 rotations of the every-bar long outcomes within each window (partner at least 5
days away). Each rotation re-scores all 6 variants on the same entry times.

**Reported, not tested (references):**
- trend-only rows (every long bar while D or W is on);
- the first M15 bar of each day with the trend on (one per day, the same count as a variant);
- for every passing variant, its excess over the trend-only reference.

**Account check** (every variant): one trade at a time, P/L = net R × $90, `payout_goal` for D,
next to every-bar long under the same rule.

## 5. What counts as worth pursuing

- The bar is the same as F-145: a variant must pass **and** reach about +0.19R net per trade, and
  pass the account-D path, before it goes to the owner for the one-shot holdout.
- If a variant passes but does not beat the trend-only reference, it is recorded as "trend, not dip".
- A pass below +0.19R net is recorded as "real but not tradeable for D".

## 6. Owner decisions needed before the run

1. Approve the 2 trend filters, the 3 depths and the "first dip of the day" entry. After approval
   they are frozen.
2. **Stack rule.** W1 and D1 are read (trend, ATR, recent high) and M15 is the entry; H4 and H1 are
   not used. Is that acceptable?
3. **Exit.** The exit object stays as every-bar's: an M15-ATR stop and a 2×ATR target. That keeps
   the comparison exact, but it is a small stop for a dip measured in D1 ATR. A wider, dip-sized stop
   would need its own walk and its own every-bar control, which is a bigger and separate test.

## 7. Limits (known before the run)

- One exit object, one recent-high length (5 days) and one ATR period.
- An uptrend in 2024–26 gold is in force most days, so the trend filter may select most of the
  sample.
- Train only.

## 8. History

- 2026-11-29: drafted after the owner chose idea 4. Nothing measured.
- 2026-11-29: the owner approved §4 unchanged and accepted leaving H4/H1 out. The exit object stays the
  every-bar one: a dip-sized stop needs its own random-entry comparison and is a separate, bigger
  test. The probe is `scripts/research/buy_the_dip_probe.py`; it reuses `timing_flow_entry_probe.py`
  for loading, scoring, the null and the account check. Run outputs sit in the gitignored
  `results/studies/buy_the_dip/`, so the numbers are copied below.

## 9. Results (train windows only; holdout not read)

**Runs**
- Slice `20261129T051820Z-w1`, full run `20261129T051857Z-w1to7` (3m27s).
- The manifest holds the sha256 of the script, the reused probe and every input.
- Corpus sha256 `af115c90…`.

**Checks (all pass)**
- Baseline long −0.090R (pooled) and −0.094R (window 1), the same as F-145.
- No D1 or W1 bar is read before its availability. The smallest lag is 0 h: the last M15 bar of a day
  reads the D1 bar it completes.
- 854 D1 and 171 W1 bars.
- The trend is on for 67.7% of long rows (D) and 78.8% (W).

**Null:** 200 rotations, 0 infeasible. Bar = 10% quantile **0.068** (5% 0.027, median 0.46).

| variant | n | net R | excess R | p | window rule | over trend-all | gross win | 1-at-a-time n, net | phase-1 pass | $20 payout share | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D_dip0.5 | 262 | +0.134 | +0.199 | 0.034 | yes | +0.196 | 40.5% | 258, +0.118 | 212 | 0.315 | **yes** |
| D_dip1.0 | 166 | −0.009 | +0.056 | 0.62 | yes | +0.053 | 36.1% | 161, −0.013 | 96 | 0.288 | no |
| D_dip1.5 | 91 | −0.045 | +0.016 | 0.91 | no | +0.013 | 34.1% | 90, −0.034 | 25 | 0.000 | no |
| W_dip0.5 | 308 | +0.060 | +0.133 | 0.12 | yes | +0.133 | 38.0% | 306, +0.058 | 239 | 0.207 | no |
| W_dip1.0 | 202 | +0.013 | +0.087 | 0.40 | no | +0.087 | 36.6% | 200, +0.024 | 137 | 0.347 | no |
| W_dip1.5 | 119 | −0.100 | −0.021 | 0.87 | no | −0.021 | 32.8% | 117, −0.082 | 37 | 0.009 | no |

**References (reported, not tested)**

| reference | n | net R | excess R | p | notes |
|---|---|---|---|---|---|
| D_trend_all | 27,764 | −0.057 | +0.003 | 0.90 | |
| W_trend_all | 32,322 | −0.068 | −0.000 | 0.99 | |
| **D_trend_first_bar** | 315 | **+0.145** | **+0.207** | **0.016** | one at a time +0.129; phase-1 pass 194; $20 share 0.325 |
| W_trend_first_bar | 357 | +0.072 | +0.139 | 0.079 | |

Every-bar long, one trade at a time: net −0.051R, phase-1 pass 188/448, $20 share 0.071.

**D_dip0.5 by window**

| window | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| excess R | +0.39 | +0.18 | +0.22 | +0.18 | +0.14 | +0.35 | −0.25 |
| n | 32 | 54 | 47 | 54 | 48 | 17 | 10 |

Before cost it makes +0.214R, and it pays 0.080R in cost.

**Decode (descriptive, after the run)**
- 163 of D_dip0.5's 262 entries (62%) are the market day's first M15 bar: 22:00 UTC in summer, 23:00
  UTC in winter, just after the daily rollover.
- An average day-open long bar makes about +0.05–0.07R gross. The day-open bars in a D1 uptrend make
  +0.22R gross.
- In the every-bar long baseline, entries at 20–21 UTC (just before rollover) carry 0.34–0.45R of
  cost (swap) against about 0.06–0.09R elsewhere. Any day-open entry gains some "excess" just by not
  paying that swap.

**Reading (against §5)**
- D_dip0.5 meets every pre-registered pass condition.
- It **does not beat the first-bar reference** (+0.199 vs +0.207 excess), and the deeper dips do
  worse. So the effect is "trend, not dip": being long at the day open when D1 closed above its
  50-day average. The dip adds nothing.
- Its net is +0.134R per trade, below the about +0.19R that D needs.
- 2026 is thin and mixed: window 6 +0.35R (n 17), window 7 −0.25R (n 10).
- Verdict: **not tradeable for D; the holdout is not spent.**
- The D1-trend day-open long (+0.145R net, p 0.016) is a *reported reference*, not a pre-registered
  test. Acting on it needs its own pre-registration, ideally with a D1-scaled exit and its own
  random-entry comparison.

**Limits**
- One exit object: an M15-ATR stop, small for a daily-scale effect.
- The rollover swap drag in the baseline.
- Train only.
