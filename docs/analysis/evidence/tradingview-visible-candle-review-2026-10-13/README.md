# Full visible-candle review: XAUUSD M15
Date: 2026-10-13 (Asia/Calcutta)
Scope: documentation and forensic CRT component replay; no runtime, production-config or dataset-registry changes.

**Result: 0 configured CRT-qualified entries across all 96 visible candles.**

The selected screenshot spans **July 6, 03:45 through July 7, 04:30, 2026**, in broker-server labels. The final candle's completed information is available at **04:45**. This count means entries satisfying the recorded CRT sequence and settings. It does not assert an optimal or strategy-independent count of profitable trades.

There are **five new sweep events and one carried-in sweep episode**. None reaches confirmed DISPLACEMENT, EXPANSION or RETEST. No trade build is attempted and no active trade exists during the visible window. Occupancy is 54 SWEEP and 42 RANGE candles.

## Episode review

All times below are broker-labelled candle opens; completed information is available 15 minutes later.

| Sweep origin | Direction / extreme | Sequential result |
| --- | --- | --- |
| July 6 03:00, carried into the visible 03:45 start | SHORT / 4185.39 | At 03:45, body 6.22 is below the 12.82 displacement minimum. Subsequent candles are bullish. The 04:45 clock reset ends this episode. |
| July 6 05:30 | LONG / 4168.82 | The first rebound at 05:45 has body 1.69 versus a 15.41 minimum; later bars are bearish or close below the sweep extreme. Reset at 08:45. |
| July 6 15:45 | LONG / 4133.26 | Rebounds are too small. At 16:30, body 7.05 is below the 9.06 minimum. Reset at 16:45. |
| July 6 17:45 | LONG / 4129.14 | Even the 18:15 bullish body of 10.89 is below the 12.87 minimum. Later candles fail size or direction. Reset at 20:45. |
| July 6 21:00 | SHORT / 4161.95 | Bearish attempts fail body size or clearance of the extreme; other bars are bullish. Reset July 7 at 01:45. |
| July 7 03:15 | LONG / 4152.06 | Subsequent bars sell off. At 04:30, the bullish close 4142.20 remains below 4152.06. Still SWEEP at the screenshot cutoff. |

The visible chart contains substantial selling and rebounds. Under these settings the CRT episodes never complete their first confirmation step. This is a concrete design question about the configured event/reference/size/reset rules; no threshold was changed to manufacture entries.

Of the 49 evaluated SWEEP-to-DISPLACEMENT attempts, 27 first fail direction, seven first fail sweep-extreme clearance, and 15 first fail the body-size minimum. Another 42 bars produce no founding sweep against their frozen range. Five founding bars pass sweep detection. These are first-failure counts: a short-circuited later gate was not evaluated.

## Settings and chronological coverage

The unchanged replay configuration is `v2_htfcrt_2026_08`, SHA-256 `3e4606692a68d6a38159231f745dd9c3ceb4cb88ddedad90bb9987cb9245de51`.

- Structural-range rebuild: latest 14 available M15 candles; then frozen.
- Reset clock: 16 received M15 candles, count basis; independent of calendar H4 boundaries.
- ATR period: 14. Body >= 1.2 ATR; body proportion >= 0.65; high-low range >= 1.0 ATR; maximum sweep age 20 candles.
- Direction and clearance: a LONG impulse must close above its own open and the prior sweep candle's low; SHORT must close below its own open and the prior sweep candle's high.
- Calendar H4 parent context comes from the existing ParentCRTFeed. The configured parent bias, spread, gap reset and HTF remaining-candle counter are supplied.

The earlier registered run starts July 6 at 01:00 and has only **29 LIVE rows in this 96-candle view**; the other 67 were startup/initialisation. It cannot establish a whole-window trade count.

This review uses the already committed [fresh forensic MT5 read](../tradingview-replay-day1-2026-10-12/mt5-refetch-M15.csv). All 96 visible OHLCV rows equal the original registered corpus exactly. Five leading June 29 rows are omitted so **432 prior candles** form a multiple of 16 before the original July 6 01:00 clock anchor. Warmup remains 78; **365 live engine candles precede the visible start**. Input begins June 29 at 02:15; all input stops at the selected 04:30 cutoff.

For **each of the 96 visible candles**, the existing BarFeatureFrame/FeaturePipeline is rebuilt with only the prefix through that candle, and its current feature row is supplied. The prior-context engine also receives prefix-only features whenever retest founding could consume them (state EXPANSION). No prior EXPANSION bars occurred. No future candle or output is used to qualify an entry.

An independent bootstrap starting one aligned 16-bar block later (416 prior candles) yields **identical states, actions, ranges, sweep references, ATR, candle geometry and entry decisions on all 96 bars**. This is a measured history-sensitivity check, not a universal convergence proof.

The new context differs from the original registered run on **one of its 29 overlapping live rows**: July 6 20:30 is SWEEP here and RANGE in the startup-limited run. Both agree from the 20:45 reset onward. The displayed July 7 04:30 conclusion is unchanged. This new diagnostic has its own input/history provenance and does not replace the original run.

## Evidence

- [Readable candle ledger](candle-review.csv): all 96 OHLC rows, states, reference levels, first failed guard and per-candle reading.
- [Full candle records](candle-review.json): actual canonical guards, operands, transitions, events, parent context and supplied features.
- [Count and episode summary](review-summary.json).
- [Input, configuration, source hashes and bootstrap sensitivity](review-provenance.json).

The component replay calls existing authorities: [CRTEngine](../../../../src/config_layer/crt_engine_v2.py), [HTFBuilder and GapDetector](../../../../src/runtime/backtest_v2.py), [BarFeatureFrame](../../../../src/features/bar_feature_frame.py), [ParentCRTFeed](../../../../src/runtime/parent_crt_feed.py), and [baseline trace hooks](../../../../src/runtime/crt_baseline_trace.py). No local detector or trade-entry formula was introduced. This is not a full BacktestRunner/fusion execution or a P&L optimization.

The previous trace's `resolver.projected_site=predicate_match` at 04:30 is a post-transition projection, not founding provenance. A separate unchanged-resolver replay established actual entry `funnel_displacement`; the prior resolver label remains DISPLACEMENT, while the accepted sweep-reference clearance check fails. This review does not adopt that label as an entry.

## All 96 candles, in order

The short reading is the first decisive recorded check. Detailed operands are retained in the JSON ledger.

| # | Broker candle open | Open | High | Low | Close | State after | Action / first failed check |
| ---: | --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 2026-07-06 03:45:00 | 4186.02 | 4189.02 | 4174.92 | 4179.80 | SWEEP | move_below_atr_min_displacement |
| 2 | 2026-07-06 04:00:00 | 4179.77 | 4192.62 | 4172.62 | 4188.89 | SWEEP | short_displacement_not_bearish |
| 3 | 2026-07-06 04:15:00 | 4188.89 | 4192.81 | 4180.68 | 4189.59 | SWEEP | short_displacement_not_bearish |
| 4 | 2026-07-06 04:30:00 | 4189.59 | 4200.48 | 4187.58 | 4198.27 | SWEEP | short_displacement_not_bearish |
| 5 | 2026-07-06 04:45:00 | 4198.27 | 4202.99 | 4185.19 | 4186.14 | RANGE | RESET |
| 6 | 2026-07-06 05:00:00 | 4186.14 | 4187.88 | 4177.10 | 4180.91 | RANGE | no_sweep_detected |
| 7 | 2026-07-06 05:15:00 | 4180.91 | 4186.09 | 4175.98 | 4177.71 | RANGE | no_sweep_detected |
| 8 | 2026-07-06 05:30:00 | 4177.71 | 4178.70 | 4168.82 | 4172.45 | SWEEP | SWEEP_DETECTED |
| 9 | 2026-07-06 05:45:00 | 4172.45 | 4175.99 | 4170.08 | 4174.14 | SWEEP | move_below_atr_min_displacement |
| 10 | 2026-07-06 06:00:00 | 4174.12 | 4176.45 | 4165.60 | 4166.70 | SWEEP | long_displacement_not_bullish |
| 11 | 2026-07-06 06:15:00 | 4166.70 | 4167.96 | 4162.67 | 4165.83 | SWEEP | long_displacement_not_bullish |
| 12 | 2026-07-06 06:30:00 | 4165.83 | 4169.32 | 4161.66 | 4162.86 | SWEEP | long_displacement_not_bullish |
| 13 | 2026-07-06 06:45:00 | 4162.86 | 4166.73 | 4161.03 | 4165.31 | SWEEP | long_close_not_above_sweep |
| 14 | 2026-07-06 07:00:00 | 4165.31 | 4166.66 | 4161.03 | 4163.57 | SWEEP | long_displacement_not_bullish |
| 15 | 2026-07-06 07:15:00 | 4163.57 | 4164.56 | 4160.30 | 4161.36 | SWEEP | long_displacement_not_bullish |
| 16 | 2026-07-06 07:30:00 | 4161.36 | 4162.50 | 4157.57 | 4160.23 | SWEEP | long_displacement_not_bullish |
| 17 | 2026-07-06 07:45:00 | 4160.23 | 4161.08 | 4158.12 | 4159.78 | SWEEP | long_displacement_not_bullish |
| 18 | 2026-07-06 08:00:00 | 4159.78 | 4161.03 | 4151.37 | 4152.20 | SWEEP | long_displacement_not_bullish |
| 19 | 2026-07-06 08:15:00 | 4152.20 | 4154.33 | 4150.64 | 4152.80 | SWEEP | long_close_not_above_sweep |
| 20 | 2026-07-06 08:30:00 | 4152.78 | 4160.37 | 4149.68 | 4155.35 | SWEEP | long_close_not_above_sweep |
| 21 | 2026-07-06 08:45:00 | 4155.36 | 4156.86 | 4144.95 | 4147.94 | RANGE | RESET |
| 22 | 2026-07-06 09:00:00 | 4147.95 | 4152.20 | 4145.77 | 4151.98 | RANGE | no_sweep_detected |
| 23 | 2026-07-06 09:15:00 | 4151.98 | 4156.68 | 4147.89 | 4156.54 | RANGE | no_sweep_detected |
| 24 | 2026-07-06 09:30:00 | 4156.54 | 4159.53 | 4153.32 | 4155.87 | RANGE | no_sweep_detected |
| 25 | 2026-07-06 09:45:00 | 4155.87 | 4156.79 | 4148.99 | 4150.31 | RANGE | no_sweep_detected |
| 26 | 2026-07-06 10:00:00 | 4150.31 | 4153.42 | 4147.22 | 4150.94 | RANGE | no_sweep_detected |
| 27 | 2026-07-06 10:15:00 | 4150.96 | 4155.70 | 4150.32 | 4152.94 | RANGE | no_sweep_detected |
| 28 | 2026-07-06 10:30:00 | 4152.94 | 4164.29 | 4151.21 | 4163.52 | RANGE | no_sweep_detected |
| 29 | 2026-07-06 10:45:00 | 4163.52 | 4166.29 | 4162.19 | 4164.49 | RANGE | no_sweep_detected |
| 30 | 2026-07-06 11:00:00 | 4164.51 | 4166.04 | 4157.16 | 4158.00 | RANGE | no_sweep_detected |
| 31 | 2026-07-06 11:15:00 | 4158.00 | 4158.72 | 4153.53 | 4155.55 | RANGE | no_sweep_detected |
| 32 | 2026-07-06 11:30:00 | 4155.56 | 4155.93 | 4148.59 | 4149.02 | RANGE | no_sweep_detected |
| 33 | 2026-07-06 11:45:00 | 4149.02 | 4152.93 | 4147.11 | 4150.57 | RANGE | no_sweep_detected |
| 34 | 2026-07-06 12:00:00 | 4150.57 | 4151.22 | 4147.93 | 4149.75 | RANGE | no_sweep_detected |
| 35 | 2026-07-06 12:15:00 | 4149.75 | 4149.85 | 4141.58 | 4143.64 | RANGE | no_sweep_detected |
| 36 | 2026-07-06 12:30:00 | 4143.57 | 4143.57 | 4136.71 | 4139.44 | RANGE | no_sweep_detected |
| 37 | 2026-07-06 12:45:00 | 4139.42 | 4144.67 | 4139.13 | 4143.22 | RANGE | RESET |
| 38 | 2026-07-06 13:00:00 | 4143.22 | 4148.68 | 4142.06 | 4148.26 | RANGE | no_sweep_detected |
| 39 | 2026-07-06 13:15:00 | 4148.26 | 4150.73 | 4147.45 | 4148.81 | RANGE | no_sweep_detected |
| 40 | 2026-07-06 13:30:00 | 4148.81 | 4155.64 | 4148.70 | 4154.43 | RANGE | no_sweep_detected |
| 41 | 2026-07-06 13:45:00 | 4154.43 | 4155.82 | 4152.46 | 4154.93 | RANGE | no_sweep_detected |
| 42 | 2026-07-06 14:00:00 | 4154.87 | 4156.34 | 4151.61 | 4154.85 | RANGE | no_sweep_detected |
| 43 | 2026-07-06 14:15:00 | 4154.85 | 4159.58 | 4153.71 | 4155.03 | RANGE | no_sweep_detected |
| 44 | 2026-07-06 14:30:00 | 4155.04 | 4158.82 | 4152.69 | 4153.67 | RANGE | no_sweep_detected |
| 45 | 2026-07-06 14:45:00 | 4153.67 | 4155.98 | 4152.04 | 4155.28 | RANGE | no_sweep_detected |
| 46 | 2026-07-06 15:00:00 | 4155.26 | 4158.55 | 4153.81 | 4156.16 | RANGE | no_sweep_detected |
| 47 | 2026-07-06 15:15:00 | 4156.16 | 4157.68 | 4145.10 | 4145.83 | RANGE | no_sweep_detected |
| 48 | 2026-07-06 15:30:00 | 4145.82 | 4146.29 | 4131.55 | 4133.38 | RANGE | no_sweep_detected |
| 49 | 2026-07-06 15:45:00 | 4133.38 | 4142.78 | 4133.26 | 4139.68 | SWEEP | SWEEP_DETECTED |
| 50 | 2026-07-06 16:00:00 | 4139.68 | 4148.52 | 4137.20 | 4141.43 | SWEEP | move_below_atr_min_displacement |
| 51 | 2026-07-06 16:15:00 | 4141.44 | 4148.85 | 4138.72 | 4142.31 | SWEEP | move_below_atr_min_displacement |
| 52 | 2026-07-06 16:30:00 | 4142.29 | 4150.50 | 4142.03 | 4149.34 | SWEEP | move_below_atr_min_displacement |
| 53 | 2026-07-06 16:45:00 | 4149.34 | 4149.61 | 4136.75 | 4140.73 | RANGE | RESET |
| 54 | 2026-07-06 17:00:00 | 4140.74 | 4147.24 | 4133.68 | 4140.62 | RANGE | no_sweep_detected |
| 55 | 2026-07-06 17:15:00 | 4140.62 | 4140.91 | 4132.46 | 4137.26 | RANGE | no_sweep_detected |
| 56 | 2026-07-06 17:30:00 | 4137.26 | 4141.88 | 4128.51 | 4130.27 | RANGE | no_sweep_detected |
| 57 | 2026-07-06 17:45:00 | 4130.27 | 4138.33 | 4129.14 | 4138.24 | SWEEP | SWEEP_DETECTED |
| 58 | 2026-07-06 18:00:00 | 4138.24 | 4146.56 | 4137.63 | 4139.83 | SWEEP | move_below_atr_min_displacement |
| 59 | 2026-07-06 18:15:00 | 4139.82 | 4151.00 | 4138.74 | 4150.71 | SWEEP | move_below_atr_min_displacement |
| 60 | 2026-07-06 18:30:00 | 4150.71 | 4152.03 | 4147.25 | 4150.08 | SWEEP | long_displacement_not_bullish |
| 61 | 2026-07-06 18:45:00 | 4150.08 | 4150.65 | 4144.92 | 4148.40 | SWEEP | long_displacement_not_bullish |
| 62 | 2026-07-06 19:00:00 | 4148.40 | 4148.44 | 4140.45 | 4140.66 | SWEEP | long_displacement_not_bullish |
| 63 | 2026-07-06 19:15:00 | 4140.67 | 4146.38 | 4140.33 | 4145.69 | SWEEP | move_below_atr_min_displacement |
| 64 | 2026-07-06 19:30:00 | 4145.69 | 4150.34 | 4145.31 | 4149.43 | SWEEP | move_below_atr_min_displacement |
| 65 | 2026-07-06 19:45:00 | 4149.43 | 4156.21 | 4148.85 | 4155.05 | SWEEP | move_below_atr_min_displacement |
| 66 | 2026-07-06 20:00:00 | 4155.05 | 4156.30 | 4152.51 | 4153.60 | SWEEP | long_displacement_not_bullish |
| 67 | 2026-07-06 20:15:00 | 4153.59 | 4159.60 | 4150.43 | 4155.47 | SWEEP | move_below_atr_min_displacement |
| 68 | 2026-07-06 20:30:00 | 4155.47 | 4159.29 | 4154.83 | 4156.78 | SWEEP | move_below_atr_min_displacement |
| 69 | 2026-07-06 20:45:00 | 4156.78 | 4161.67 | 4156.34 | 4161.31 | RANGE | RESET |
| 70 | 2026-07-06 21:00:00 | 4161.33 | 4161.95 | 4155.48 | 4158.22 | SWEEP | SWEEP_DETECTED |
| 71 | 2026-07-06 21:15:00 | 4158.22 | 4163.15 | 4158.22 | 4161.91 | SWEEP | short_displacement_not_bearish |
| 72 | 2026-07-06 21:30:00 | 4161.86 | 4167.46 | 4159.78 | 4164.18 | SWEEP | short_displacement_not_bearish |
| 73 | 2026-07-06 21:45:00 | 4164.18 | 4165.26 | 4162.13 | 4163.92 | SWEEP | short_close_not_below_sweep |
| 74 | 2026-07-06 22:00:00 | 4163.98 | 4165.45 | 4159.09 | 4159.47 | SWEEP | move_below_atr_min_displacement |
| 75 | 2026-07-06 22:15:00 | 4159.50 | 4163.44 | 4158.84 | 4162.94 | SWEEP | short_displacement_not_bearish |
| 76 | 2026-07-06 22:30:00 | 4162.94 | 4163.13 | 4159.84 | 4161.27 | SWEEP | move_below_atr_min_displacement |
| 77 | 2026-07-06 22:45:00 | 4161.27 | 4165.18 | 4161.26 | 4163.79 | SWEEP | short_displacement_not_bearish |
| 78 | 2026-07-06 23:00:00 | 4163.79 | 4164.56 | 4161.02 | 4161.05 | SWEEP | move_below_atr_min_displacement |
| 79 | 2026-07-06 23:15:00 | 4161.05 | 4163.32 | 4160.80 | 4163.01 | SWEEP | short_displacement_not_bearish |
| 80 | 2026-07-06 23:30:00 | 4163.00 | 4164.92 | 4162.66 | 4162.93 | SWEEP | short_close_not_below_sweep |
| 81 | 2026-07-06 23:45:00 | 4162.88 | 4164.87 | 4162.83 | 4164.87 | SWEEP | short_displacement_not_bearish |
| 82 | 2026-07-07 01:00:00 | 4166.38 | 4167.70 | 4161.47 | 4166.05 | SWEEP | short_close_not_below_sweep |
| 83 | 2026-07-07 01:15:00 | 4166.05 | 4167.38 | 4165.10 | 4166.07 | SWEEP | short_displacement_not_bearish |
| 84 | 2026-07-07 01:30:00 | 4166.07 | 4168.49 | 4166.06 | 4167.34 | SWEEP | short_displacement_not_bearish |
| 85 | 2026-07-07 01:45:00 | 4167.34 | 4167.87 | 4164.22 | 4164.44 | RANGE | RESET |
| 86 | 2026-07-07 02:00:00 | 4164.40 | 4165.65 | 4163.13 | 4165.57 | RANGE | no_sweep_detected |
| 87 | 2026-07-07 02:15:00 | 4165.57 | 4165.68 | 4163.03 | 4163.34 | RANGE | no_sweep_detected |
| 88 | 2026-07-07 02:30:00 | 4163.34 | 4165.28 | 4160.98 | 4162.06 | RANGE | no_sweep_detected |
| 89 | 2026-07-07 02:45:00 | 4162.06 | 4163.76 | 4157.04 | 4157.44 | RANGE | no_sweep_detected |
| 90 | 2026-07-07 03:00:00 | 4157.44 | 4158.37 | 4152.86 | 4156.15 | RANGE | no_sweep_detected |
| 91 | 2026-07-07 03:15:00 | 4156.15 | 4160.58 | 4152.06 | 4159.91 | SWEEP | SWEEP_DETECTED |
| 92 | 2026-07-07 03:30:00 | 4159.91 | 4162.75 | 4148.47 | 4149.73 | SWEEP | long_displacement_not_bullish |
| 93 | 2026-07-07 03:45:00 | 4149.75 | 4153.88 | 4145.34 | 4146.11 | SWEEP | long_displacement_not_bullish |
| 94 | 2026-07-07 04:00:00 | 4146.07 | 4148.18 | 4137.97 | 4141.78 | SWEEP | long_displacement_not_bullish |
| 95 | 2026-07-07 04:15:00 | 4141.78 | 4142.93 | 4125.77 | 4132.70 | SWEEP | long_displacement_not_bullish |
| 96 | 2026-07-07 04:30:00 | 4132.70 | 4142.32 | 4132.30 | 4142.20 | SWEEP | long_close_not_above_sweep |
