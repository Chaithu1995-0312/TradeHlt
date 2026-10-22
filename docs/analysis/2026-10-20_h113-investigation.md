# H113 investigation and continuation record

All dates below are UTC. Historical results remain frozen.

## Entry-close zone snapshot

| Zone | Range USDT | Origin candle opens UTC | First recorded availability UTC | Distance score |
|---|---|---|---|---|
| Bullish FVG | 63,781.69–63,979.30 | 2026-08-17T12:00:00Z | 2026-08-17T20:00:00Z | 0.734169 |
| Bullish order block | 62,716.00–63,140.00 | 2026-08-16T20:00:00Z | 2026-08-17T04:00:00Z | 0.995560 |
| Bullish rejection block | 62,716.00–62,900.00 | 2026-08-16T20:00:00Z | 2026-08-17T08:00:00Z | 0.998674 |

## Scope and identity

H113 only: ACCUMULATION-FVG-WICK-001, BTCUSDT Binance spot H4. Signal candle 18 August 2026 08:00–12:00 UTC; long activation at its 12:00 close, 64,351.19. Frozen reference stop 64,008.66128571429, TP1 64,693.718714285715, TP2 65,036.24742857143. This is a hypothetical all-bar equation selection; the recorded CRT state remains RANGE with action NONE. It is not an executed CRT trade.

## Why this row matched

At the entry close: AMD ACCUMULATION, fvg_present=1, lower_wick_ratio=0.35305532813072205. The frozen equation requires 0.2772085964679718 < lower_wick_ratio <= 0.44798438251018524. Order-block presence and rejection-block presence are context; neither is a requirement of this equation.

## Investigation chronology

1. The frozen H4 walk recorded TP1_BE_STOP, +0.75R gross. Its production branch makes one state transition per bar; the 12:00–16:00 H4 bar spans both targets, without separately processing both target transitions.

2. M15 narrowed both target touches to 14:15–14:30 UTC, but could not order competing touches.

3. Same-venue M5 narrowed TP1 to 14:20–14:25 and TP2 to 14:25–14:30. The TP1 M5 candle's low was below the future raised stop, leaving its ordering unresolved.

4. Official Binance M1 archive for 18 August was downloaded and SHA-256 checked against its official checksum. All 1,440 minutes are contiguous; UTC microsecond timestamps are decoded explicitly. Canonical aggregation exactly reproduces 48 M5, 16 M15 and one H4 candle for 12:00–16:00, including volume and the frozen H4 target bucket.

5. M1 establishes TP1 during 14:24–14:25, then TP2 during 14:29–14:30 UTC. From the TP1 minute through the TP2 minute the lowest low is 64,684.05, above the canonical raised stop 64,522.45435714286. The initial stop was not touched before TP1. Exact seconds remain unknown.

6. A separately identified current-code canonical M1 walk closes TP1_TP2 at +1.5R gross with 50% at each target. Original H4 labels, account table, totals and win rates remain unchanged. This is not live-fill evidence or historical engine parity.

## FVG formation and availability

The bullish FVG uses three H4 candles: 17 August 08:00–12:00, 12:00–16:00 (middle/origin index 135), and 16:00–20:00 UTC. The first candle high is 63,781.69 and the third candle low is 63,979.30. The gap becomes knowable at 20:00 on 17 August, after the third candle closes. It is selected and unfilled at H113's entry close. A newer FVG [64,227.27, 64,266.00] temporarily replaced it in the saved 17 August 20:00 candle snapshot; after that newer gap was filled, the older surviving gap was selected again. Presence means an active gap exists; it does not mean the entry candle touched it.

## Order-block formation and availability

The order-block origin is the bearish 16 August 20:00–17 August 00:00 UTC candle: open 63,108.80, high 63,140.00, low 62,716.00, close 62,900.00. The zone uses its full low-to-high range. The first saved bullish OB appears on the 17 August 00:00–04:00 candle, known at 04:00. That candle closes at 63,429.21 above the previously confirmed swing high 63,175.00. The code looks for the nearest prior opposite-colour candle and excludes the confirming break candle from subsequent mitigation checks. Later break events can reuse this same origin; its origin time is not its confirmation time.

## Rejection-block formation and availability

The bullish rejection block is the lower wick of that same origin candle: [62,716.00, 62,900.00]. The saved swing half-window k=2 requires two H4 candles to the right before publication: the 17 August 00:00 and 04:00 candles. It first appears at the 04:00–08:00 candle close, 08:00 UTC. It remains live at entry. The entry snapshot records no live bearish rejection block. A rejection block is a wick zone, not an order rejection and not a rejection pattern on the entry candle itself.

## What these zones mean for H113

All three selected bullish zones lie below the entry candle low, 64,087.98. The entry candle did not revisit any of them. The future H4 12:00–16:00 low is 64,027.85, still above the FVG top 63,979.30. The initial stop is also above that FVG. Thus this example supports only the observation that an existing bullish FVG and deeper bullish context were present; it does not demonstrate an FVG/OB/rejection retest entry. Distance scores are signed ATR-normalized tanh values, not prices or win probabilities. Entry-bar pin_lower, hammer and rejection_intensity_lower are all 0 in the recorded schema.

## Evidence boundaries

Saved chart zones are observation overlays, not recorded execution decisions; presence/distance values are independently stored in feature_states.jsonl and match this entry snapshot. The current canonical SMC finders agree with the saved zone ranges and origins for this row only. Their source hashes are recorded. The bounded corpus uses the original identity-only admission and Binance UTC clock; the earlier M1 parent reconstruction used full sequence checks. No production feature, configuration, execution or old performance result was changed.

## Continuing investigation — row-only handoff

Completed: timing order, same-venue reconstruction, entry-close schema, exact zone ranges, origin versus availability times, and whether this candle retested those zones.

Open: whether these context conditions explain any performance across other examples is untested. Actual costs and executable fills are unverified. Before any aggregate revision, define a consistent finer-cadence measurement policy and apply it to the whole selected set, retaining original labels beside revised evidence. Do not use H113 alone to retune the equation or infer a win rate. Continue from these evidence files without overwriting the archive or silently recomputing the old portfolio. No background monitoring has been started.

## Relevant H4 candles

| Candle opens UTC | Candle closes UTC | Open | High | Low | Close |
|---|---|---|---|---|---|
| 2026-08-15T20:00:00Z | 2026-08-16T00:00:00Z | 63,126.07 | 63,175.00 | 63,076.96 | 63,086.01 |
| 2026-08-16T20:00:00Z | 2026-08-17T00:00:00Z | 63,108.80 | 63,140.00 | 62,716.00 | 62,900.00 |
| 2026-08-17T00:00:00Z | 2026-08-17T04:00:00Z | 62,900.00 | 63,520.00 | 62,751.10 | 63,429.21 |
| 2026-08-17T04:00:00Z | 2026-08-17T08:00:00Z | 63,429.21 | 63,717.17 | 63,429.21 | 63,514.45 |
| 2026-08-17T08:00:00Z | 2026-08-17T12:00:00Z | 63,514.45 | 63,781.69 | 63,295.00 | 63,631.10 |
| 2026-08-17T12:00:00Z | 2026-08-17T16:00:00Z | 63,631.11 | 64,227.27 | 63,444.17 | 64,200.00 |
| 2026-08-17T16:00:00Z | 2026-08-17T20:00:00Z | 64,200.00 | 64,610.01 | 63,979.30 | 64,309.96 |
| 2026-08-18T08:00:00Z | 2026-08-18T12:00:00Z | 64,198.97 | 64,402.35 | 64,087.98 | 64,351.19 |

## Source trail

- [Timing report](../artifacts/2026-10-20_h113-intrabar-evidence.html)
- [Full timing evidence](../../results/research/h113_intrabar_20261020/evidence.json)
- [This row's zone evidence](../../results/research/h113_intrabar_20261020/zone_context.json)
- [Minute window](../../results/research/h113_intrabar_20261020/minute_window.csv)
- [Original account table](../artifacts/2026-10-20_equation-trade-account-table.html)
- [Frozen equation](../../results/research/accumulation_long_equation_check_20261020/contract.json)
- [FVG authority](../../src/features/smc/fvg.py)
- [Order-block authority](../../src/features/smc/order_block.py)
- [Rejection authority](../../src/features/smc/rejection.py)
- [Chart overlay provenance](../../tools/btc_chart/render_btc.py)
