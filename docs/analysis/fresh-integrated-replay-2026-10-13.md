# Fresh cost capture and integrated replay — 2026-10-13

**Result:** The existing integrated backtest completed on the fixed September 28–October 12 evaluation period: **27 sweeps → 6 displacement confirmations → 4 expansion confirmations → 2 retests → 0 filled trades**. Both retests failed the existing OFF_SESSION filter. Trace-off/on runs have identical normalized events, CRT telemetry and summaries.

This completes capture and replay of the **existing path**. It does not implement or validate the reviewed next-quote entry / persistent frozen-sweep invalidation / expiry-precedence / netRR≥1.5 design. Costs were captured and audited separately; the runtime still reports its existing G1/G2 cost model. With zero fills there is no realized trade to reprice, no nonzero-trade execution parity evidence and no measured strategy profitability.

## Verified capture

| Quantity | Evidence | Interpretation |
|---|---|---|
| Full spread | Median 0.09, p90=0.11 USD/oz; 2,967,116 ticks | Fresh14-day quote sample, September 28 20:37:22–October 12 20:37:22 UTC |
| Commission | Normalized median 0.04 USD/oz/side, 11 positions | Fresh read of historical charges; not necessarily a separate fee booked on each leg |
| Entry STOP slippage | Median 0.09, p90=0.32 USD/oz, 7 fills | All fills were August 6; not new execution samples |
| MARKET execution | Four entry fills in history, zero usable request-price references | Market-entry slippage remains UNMEASURED; zero usable samples does not mean zero market entries |
| Protective SL exits | No separately measured protective-stop sample | Entry STOP slippage is only a proxy for protective-stop execution |
| TP / timeout market exits | UNMEASURED separately | Do not silently assign the limit-style cost |
| Contract carry | LONG−0.5759, SHORT+0.39793 USD/oz/night; Wednesday triple-day declaration | Current demo specification; historical charged rates, exact rollover time and application remain separate questions |

The connection is ICMarketsSC-Demo / Raw Trading Ltd, USD deposit currency, DEMO. The 22 anonymized historical deal legs span **August 6 08:37:12–08:38:39 UTC**. Contract size 100 oz/lot, volume step/min0.01 and broker maximum 100 lots were read. The strategy configuration's maximum remains 10 lots. The demo leverage read is 5000; this is not evidence of funded-account affordability or authorization to change either account's assumptions.

A separate quote snapshot at 20:49:03 UTC showed Bid4170.02 / Ask4170.42, a0.40 spread. In the captured 20 UTC hour, spread p90 is0.40. Thus 0.09 is a median, not an execution cap. Tick capture is aggregated, not a complete historical arrival-quote/fill-reference archive.

The existing [capture tool](../../scripts/research/xauusd_mt5_cost_calibration.py) / [extractor](../../src/research/mt5_cost_calibration.py) generated a report saying “Nothing outstanding”. That statement is too broad: its own MARKET/SL-exit reference gaps above remain unresolved. This evidence pack preserves the original outputs and records the limits rather than promoting that sentence as established truth. No orders were placed.

## What the cost equation now supports

The canonical [ComponentCostModel](../../src/research/costs.py) loads the new manifest and explicitly marks entry slippage **PROXY_FROM_STOP**. Its same-day conditional round trips are:

    stop-style proxy: 2×0.045 spread +2×0.04 commission +0.09 entry +0.09 stop =0.35 USD/oz
    limit-style TP:   2×0.045 spread +2×0.04 commission +0.09 entry            =0.26 USD/oz

Both values were evaluated through the existing authority and checked. The first uses entry-STOP measurements as proxies for MARKET entry and protective-SL exit; the second additionally assumes a limit-style TP. A triggered-market TP or timeout cannot inherit 0.26 automatically. Current swap was loaded, but these figures exclude carry.

For a common quote reference, raw stop distanceR0, target distanceQ0 and alternative losing/winning-path costscL/cW:

    NetRR = (Q0−cW)/(R0+cL)
    Q0_min = 1.5(R0+cL)+cW

With R0=5,cL=0.35,cW=0.26, required quote reward is 8.285; a LONG reference 4000 requires target 4008.285. This is a conditional illustration, not a fresh trade or instruction to manufacture a farther target. Actual entry/exit fills already embed spread/slippage: deduct only explicit fees/carry additionally, once.

The old ATR-scaled assumptions remain a stress scenario. The fresh spread sample supports a much smaller ordinary median cost, but the only fill-slippage sample remains seven historical demo entry STOPs. It does not calibrate current MARKET/SL/TP tails. Spread capture overlaps the replay period; these are retrospective diagnostics, not a sealed cost forecast.

## Frozen candles, clock and run identity

The period and cutoff were saved before inspecting outcomes. Final input:

- 1469 native M15 candles, September 21 01:00 through October 12 23:00 **broker-labelled open times**.
- 460 candles before September 28 for startup context; 1009 evaluation candles.
- SHA-256: ce0f63f02064a8b4e07cd38a40400d718c697d5fb37392b68cdfecae34cc137e.
- Explicit [dataset binding](../governance/datasets/XAUUSD_MT5_FRESH_20260921_20261012.json), with no legacy-path rewrite.
- User-approved MT5_SERVER_NY_DST clock; observed offset+10800s. Corpus timestamps were not relabelled.
- Active v2_htfcrt_2026_08 configuration; source snapshot 121fc82. Production configuration was not edited.

The first fetch returned 1463 rows. Refetch returned 1472 and changed two overlapping rows: October 12 21:00 volume4019→ 4018;21:30 low4168.37→ 4168.08,close4169.52→ 4169.12,volume2532→3532. The cause is UNVERIFIED. The fixed-cutoff final 1469 rows were identical on a subsequent confirmation fetch. Three later rows were excluded, including the then-forming candle.

Dataset admission and clock checks passed. Whole-sequence integrity returned WARN with no hard failures, zero expected missing candles and 15 reported intra-session gaps, largest 12 bars, classified within the session-aware thresholds. This is not universal OHLCV closure. “Fresh” means later than the previous July/August comparison; untouched status across all repository experiments is not established.

The full [BacktestRunner](../../src/runtime/backtest_v2.py) ran twice against isolated copies of the same config, with construction observation off/on. Both streams have 1469 rows, and every saved bar snapshot matches source OHLCV. Comparison drops only run_id/identity_status from events,run_id from telemetry, and run_id/artifact_timestamp from summaries. No market/decision timestamp or gate is excluded.

Evaluation state occupancy: RANGE 328,SWEEP 236,DISPLACEMENT 9,EXPANSION 434,RETEST 2. These are candle counts, distinct from transition counts. Engine/resolver state labels agree on 533 evaluation candles and differ on 476; this describes differing constructions, not semantic correctness. Both say SWEEP on 216 of the 236 candles where the engine says SWEEP; the resolver says DISPLACEMENT on the other 20.

The generated summary says total_setups=0 and profit_factor=999. Neither is an ideal-trade total or meaningful performance statistic here. The event stream records two actual retests; with zero trades, win rate, expectancy and profit factor are undefined.

## Entry, stop, target and invalidation links

Both candidates are SHORT and were rejected before an order existed. Actual entry,SL andTP are **null**, actual lots **zero**. The following references preserve the price linkage for audit; they are not fills. Stops use [ExecutionEngine.stop_price](../../src/config_layer/crt_engine_v2.py), saved founding candles and ATR frozen at displacement confirmation.

| Candidate | Founding displacement | Retest close reference | Frozen sweep stop | Opposite range boundary saved at displacement | Conditional single-target netRR |
|---|---|---:|---:|---:|---:|
|D-462|September 28 17:00|4158.30|4173.67386|4140.70|1.103|
|D-877|October 5 05:45|4147.10|4154.46671|4135.72|1.441|

NetRR uses same-day 0.35 loss-path / 0.26 limit-style win-path proxies at the rejected legacy entry reference. With 0.35 on the winning market-exit proxy it is 1.097 / 1.429. These figures do not include carry or establish objective validity, executable next-quote geometry, target reachability or the existing partial-exit payoff. They are not admission results from the redesigned strategy.

- **D-462:** retest September 29 18:45,99 bars/25.75 hours after displacement. The frozen displacement stop 4159.53386 was breached by the 14:15 close 4159.64, known at 14:30. The frozen sweep stop was not closed through before retest. Its boundary-reference netRR is below 1.5.
- **D-877:** retest October 5 17:45,48 bars/12 hours after displacement. The frozen sweep stop 4154.46671 was breached by the 09:15 close 4154.76, known at 09:30. The frozen displacement stop 4156.85671 was breached by the 10:30 close 4159.23, known at 10:45.

The recorded filter decisions are September 29 19:00 and October 5 18:00, both OFF_SESSION; their completed-bar availability is 19:15 and 18:15 respectively. A reviewed next-quote design must not fill retrospectively at the earlier retest close.

These findings explain two different design concerns: one retained setup has insufficient boundary-reference RR, and one was already sweep-invalidated. A latch/reset change could also create later new setups; auditing these two recorded candidates cannot establish the redesigned strategy's total trades.

For the requested hypothetical accounts A (₹10lakh) and B (₹1lakh), this existing-path replay has zero filled trades and therefore zero strategy P&L for each. The runner directly simulated the configured ₹1 lakh account;A's unchanged value follows only from no trades. It did not exercise the30%-allocation sizing rule. Neither account's investment-recovery claim is tested.

## Validation, saved evidence and remaining work

- Canonical cost/gap-fill tests:24 passed, 2 skipped. The skipped tests still refer to the absent August 6 manifest; the **new** manifest and every referenced output hash were checked separately.
- Trace-off/on event, telemetry and normalized summary equality asserted; all 1469 snapshot OHLCV joins asserted; all 1009 evaluation candles counted.
- Construction baseline:136 passed, 1 failed on the pre-existing session-log count cap. No whole-repository green claim.
- Required corpus/documentation checks are executed by the completion validator and recorded in its manifest.
- [Complete structured summary](evidence/fresh-integrated-replay-2026-10-13/summary.json), including artifact/source hashes, six episodes and both stop diagnostics.
- [Frozen pre-outcome contract](evidence/fresh-integrated-replay-2026-10-13/replay-contract.json).
- [Reproduction transcript](evidence/fresh-integrated-replay-2026-10-13/calculation-transcript.md).

Local broker outputs, anonymized leg evidence, raw input versions and full runs remain under the ignored results/research/fresh_integrated_20261013 and data/mt5 trees. No source code, active strategy settings or live orders changed. Independent narrated market adjudication, approved lifecycle implementation and a replay with nonzero fills remain necessary before profitability or migration correctness can be established.
