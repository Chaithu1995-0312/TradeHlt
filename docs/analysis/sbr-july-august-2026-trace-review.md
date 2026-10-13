# July-August 2026 recorded trade trace review

Review result: no discrepancy found in the reviewed filled-trade lifecycle, stop/target math, sizing or cashflow. This does not validate an economic edge. Under the recorded proxy execution model, sampled price outcomes explain most of the loss.

## Scope and evidence

Read all18 saved comparison books and the original admitted2,300-row M15 corpus. Examined137 trade instances (repeated account/cost/arm observations, not137 independent setups;12distinct entry timestamps). Verified18 saved result fingerprints and the declaration/corpus byte hashes. Existing measurement seal passes with27mutation classes COMPLETE and forward UNTESTED.

Performed1,817 checks: complete closed H4 parent rejection, crossing, later retest, next available opening quote, no intervening reclaim/expiry/gap cancellation, frozen signal stop/ATR, entry geometry, net1.5R target, legal risk-based size, chronology, first executable exit and reconciled cash/capital. Also verified137same-reference cost identities. No failed checks. No candle while a position was held hit both SL and TP. Scope is filled-trade review; not an independent enumeration of every absent setup.

The [machine-readable review](evidence/sbr-july-august-2026-historical/trace-review.json) includes every cell/trade and its chronological candle walk. Original replay files, strategy sources, frozen specification and forward dates were preserved.

## Baseline trades in sequence

All SHORT,0.01lot. Broker timestamps below (UTC+3 during this period); intrabar exit timestamps are candle-open labels, not exact fill times. Entry/exit are modeled fills; SL/TP are Ask trigger prices.

| Entry broker time | Entry | SL | TP | Exit fill | Reason | SL distance / ATR | Net INR |
|---|---:|---:|---:|---:|---|---:|---:|
| 2026-07-08T14:30:00 | 4050.14000 | 4057.28371 | 4038.99943 | 4057.37371 | SL_HIT | 0.532 | -614.35 |
| 2026-07-16T17:15:00 | 3989.00000 | 4000.38586 | 3971.49621 | 4000.47586 | SL_HIT | 0.755 | -970.69 |
| 2026-07-16T19:30:00 | 3987.45000 | 3994.61114 | 3976.28329 | 3992.23000 | THESIS_RECLAIM | 0.504 | -408.24 |
| 2026-07-20T17:15:00 | 3998.73000 | 4009.71729 | 3981.82407 | 4006.92000 | THESIS_RECLAIM | 1.295 | -694.68 |
| 2026-08-03T15:45:00 | 4044.93000 | 4054.47000 | 4030.19500 | 4030.28500 | TP_HIT | 1.373 | 1,223.46 |
| 2026-08-05T02:30:00 | 4067.14000 | 4075.96457 | 4053.47814 | 4076.05457 | SL_HIT | 1.674 | -755.54 |

1. July8 14:30: signal body0.47 against ATR13.41857. Retest high4054.51 produces SL4057.28371. Entry candle Ask high4065.88 crosses SL, while Ask low4041.67 remains above TP4038.99943. Valid entry-bar SL; OHLC cannot tell whether its favorable low happened before or after the stop.
2. July16 17:15: signal body0.98 against ATR15.07929. SL4000.38586; entry candle Ask high4000.70 crosses it. TP3971.49621 is untouched. Valid entry-bar SL.
3. July16 19:30: entry candle closes3992.05 above broken level3990.41; its Ask high3992.65 remains below SL3994.61114. Exit queues at19:45 and fills next opening Ask3992.14 plus0.09slip =3992.23. Net-0.66293R. The19:45candle later trades through SL, but the position already exited at its OPEN. Using that later high to replace the reclaim exit would introduce a timing error.
4. July20 17:15: entry candle closes4006.74 above level4006.51 without touching SL4009.71729. Next17:30OPEN produces exit4006.92. Net-0.74122R. That exit candle later crosses SL; its later high is not available at the open exit.
5. August3 15:45: position survives the prior completed candles and reaches TP4030.195 in the16:30candle; modeled exit4030.285 after slippage. Net+1.5R exactly. Exit-bar low4019.08 is not an achievable target known at entry, nor proof the entire favorable move occurred before the recorded exit.
6. August5 02:30: SL distance8.82457 versus ATR5.27286, or1.674ATR. SL is hit in the03:15candle; target untouched. This losing trade already has the widest baseline stop in ATR terms, so the traces do not support a blanket conclusion that all stops were too tight.

## Seventh SBR trade in accounts A and B

July8 13:00: entry4043.24, SL4055.40486, TP4024.56771. SL hit in13:15candle. Ordinary loss at the minimum0.01lot would be INR1,036.128, exceeding baseline initial risk INR1,000; baseline correctly rejects it. Larger A/B budgets admit it. The additional fill is a legal-sizing consequence, not account-specific signal drift.

## Cost and risk equations checked

With spread s, entry slip e, stop slip u, market-exit slip v and round-trip commission c (all USD/oz):

    E = next Bid open - e
    SL_Ask = closed retest Bid high + s + 0.2 ATR
    D = SL_Ask - E + u + c
    TP_Ask = E - [1.5 D + v + c]
    net P&L INR = (E - exit_fill - c + signed_carry) * lots * 100 * 84

Thus an ordinary SL is-1R and a TP is+1.5R after the declared costs. A reclaim exit has its own actual return. No double commission, spread or slippage subtraction found. Risk budget includes costs and lot sizes floor to the legal step.

For the6BASE baseline fills, spread INR45.36 +entry slippage INR45.36 +exit slippage INR45.36 +commission INR40.32 =INR176.40 total friction, carry0. Signal-close to next-open Bid gaps are-0.09 to+0.01USD/oz; recorded entry timing is not drifting by a full candle.

Accounting identity on the SAME trigger references:

    Bid-reference cash = sum((entry_Bid - (exit_reference_Ask - spread)) * lots * 100 * 84)
    net cash = Bid-reference cash - spread_cost - entry_slip_cost - exit_slip_cost - fees + carry
    -2220.048 = -2043.648 - 176.400

This decomposition is not a zero-cost strategy rerun: removing costs can change admission, stop/target quotes, sizing and exits. BASE full friction0.35USD/oz is3.03% to4.79% of ordinary planned loss distance across these6trades. It is not the roughly32% tight-stop example from the earlier, different trade.

## What the traces support

- Timing, stop anchor, target formula and exit precedence match the frozen specification on reviewed fills.
- Two entry-bar SL signals had small bodies relative to ATR (0.035 and0.065ATR), although both exceeded the0.35absolute friction gate. Passing a cost threshold is not evidence of directional continuation.
- Entries were0.094 to1.436ATR below the broken level. The winner was1.036ATR below it; this tiny sample cannot select an entry-distance cutoff.
- Stop distance ranged0.504 to1.674ATR, distinct from the0.2ATR buffer beyond the retest high. No prospective stop multiplier is selected from this review.
- Reclaim exits follow actual close evidence and next-open pricing. Wider stops or delayed invalidation are separate hypotheses and cannot be credited with future paths here.
- No observed signal success implies that1.5RR guarantees account recovery. The6baseline trades contain1winner and5losses; the planned reward ratio does not establish positive expectancy.

## Limits

Ask prices use a constant spread proxy; actual historical spread, slippage and tick sequence are unknown. OHLC extrema in an intrabar exit candle may occur after the exit; they are not realized MFE/MAE. Rows marked open_exit contain full-candle context, but later HLC is excluded from the exit walk. No chart-wide ideal-trade count, new strategy variant or economic validation is claimed. Forward validation remains UNTESTED.
