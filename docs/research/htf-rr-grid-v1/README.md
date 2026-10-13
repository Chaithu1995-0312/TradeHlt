# Frozen H4/H8 RR comparison — version 1

This package predeclares the comparison before any altered-target market replay.
**Adapter implementation: pending. Market comparison: NOT RUN.**
The July–August candles and previously selected feature rules are already exposed; this is a historical research comparison, not an untouched validation sample.

## Grid

| Dimension | Fixed declaration |
|---|---|
| Target multiples | 1.5R, 3R, 5R |
| Signal candles | Completed H4 and H8 |
| Execution candles | M15 opening quotes and exit paths |
| Directions | LONG and SHORT |
| Period | July 16–August 7, 2026, broker calendar |
| Stops | Same signal-candle extreme and 0.2 higher-frame ATR buffer |
| Accounts | Baseline, A and B from the recorded study |
| Costs | BASE, SPREAD_011 and JOINT_TAIL_PROXY |
| Position management | One full-size target; no partial, trailing or reclaim exit |

Two populations answer different questions:

1. **Paired candidates:** 666 existing pre-entry candidate records × 3 targets = **1,998 records**. Each candidate keeps the same entry, stop and direction across targets. These labels overlap and are not a portfolio.
2. **Sequential portfolios:** 2 frames × 3 targets × 3 costs × 3 accounts × 5 frozen entry arms = **270 books**. A farther target can occupy a position longer and cause later signals to be skipped. Each book recalculates legal lots and its own capital.

The entry arms are the existing breakout, sweep/reclaim, all-LONG control, all-SHORT control and selected-feature pair. All thresholds, prior-range definitions, signal identities, source data and cost/account assumptions are pinned. No new feature fitting is permitted.

## Target and money equations

Let d=+1 for LONG and d=-1 for SHORT. E is the actual modeled entry fill. SL is the trigger-side stop: Bid for LONG, Ask for SHORT.

    R = d(E - SL)
    D = R + stop_slippage + round_trip_commission + carry_reserve
    Q(m) = m D + market_exit_slippage + round_trip_commission + carry_reserve
    TP(m) = E + d Q(m)
    net cash = [d(exit_fill - E) - round_trip_commission + signed_carry] × lots × 100 × 84
    net_ordinary_r = net cash / (lots × 100 × 84 × D)

The existing zero funding reserve is preserved for a clean target comparison. Therefore m is planned ordinary net RR before unreserved overnight funding or gap excess; it is not a promise of the final realized multiple.

Spread and entry slippage already affect entry/trigger geometry. Exit slippage is charged in the exit fill. Commission and signed carry are charged once. The native oracle cost subtraction is not applied again.

## Matching oracle basis

The complete contract is [oracle-basis.json](oracle-basis.json). The composed adapter is proposed and must be implemented, registered and source-bound before execution.

- **Opening quote first:** settle a stop or target already crossed at the OPEN before inspecting that candle's later high/low. Stop gaps receive adverse opening-price execution and slippage; target gaps receive no favorable improvement.
- **Entry candle:** use the existing ReviewedExecution arithmetic after the opening fill, checked against an independent direct evaluator. The native oracle excludes its actual entry candle; do not falsify entry indices to bypass that guard.
- **Later candles:** after the opening-quote prepass, use one-candle trigger steps through multi_tp_walk and reference_walk. Disable partial exits, stop policies and trailing. Both TP fields hold the same terminal target.
- **Reference compatibility:** the main kernel uses trail_fraction=None. The reference walker receives the inactive numeric0.0 with partial_fraction=0, because its current implementation rejects None. Six synthetic raw-R checks confirmed equivalent full-position targets.
- **No artificial timeout:** a native one-step TIMEOUT means no trigger in that step. Continue the position. The file's end remains unresolved; never book the timeout marker as an exit.
- **Separate units:** record native_rr_gross, net_raw_r and net_ordinary_r under distinct names. Existing generic measurement-basis tokens alone do not describe this composed quote/entry-bar/normalization contract.
- **Ambiguity:** SL-first is the primary intrabar convention. Retain observable outcome bands as diagnostics. Known opening quotes take precedence over later intrabar ambiguity.

The native oracle supplies raw trigger events and an independent twin; ReviewedExecution supplies actual modeled execution/cost arithmetic. A declaration must not falsely stamp the entire composed lifecycle as native multi_tp_walk.

## Admission and validation gates

Before comparing market outcomes:

1. Verify this freeze, data/clock admission and actual executable source bindings.
2. Register the composed walk/fill/cost/normalization identities through repository authorities.
3. Pass the entry-bar, opening-gap, cost-once, ambiguity, censoring and prefix-causality fixtures listed in [validation-plan.json](validation-plan.json).
4. Reproduce all **90 original 1.5R books**, including entries, exits, lot sizes, funding, rejects and unresolved positions, within declared tolerances.
5. Run the complete 3R and 5R grid once and publish every attempt.

Design-only hash, arithmetic and synthetic compatibility checks do not satisfy those future adapter gates.

Report settled cash separately from unresolved positions and any last-observed-close mark. Unresolved outcomes block full-population “best RR” claims. Any common-settled subset is a diagnostic only. Preserve the earlier 56-rule feature search and all 270 portfolio comparisons in selection history.

No production settings, original SBR declarations, forward dates or existing study outputs change.
