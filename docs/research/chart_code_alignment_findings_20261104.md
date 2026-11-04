# Candle-chart and code alignment: findings and limits

Date: 4 November 2026. Status: recorded findings and design decisions only. No runtime implementation, production tuning, new backtest or additional state trace in this pass. Trading meaning and explicitly defined measurements govern semantic equality; code describes observed behavior and does not independently certify the intended meaning.

## How far alignment can go

For fully specified closed-bar rules, we can target exact agreement between independently specified expected events, numerical equations, runtime state transitions and chart annotations on the same admitted data. That is an engineering target, not an achieved 100% semantic certification or a promise of profitable entries. A defensible global alignment percentage is currently unavailable: the full reference/clock/consumer certification is incomplete.

| Alignment layer | Maximum justified scope | Current limitation |
|---|---|---|
| Displayed OHLCV | Exact source-row agreement and correct time labels for each displayed bar | Already checked in the reviewed windows; historical native Bid/Ask/Last and volume-source certification remain separate |
| Equations and levels | Reproduce declared units, denominators, reference selection, thresholds and inclusive boundaries | Frozen range, displacement body, absolute ATR and signed pullback must remain distinct measurements |
| State transitions | Exact deterministic outcomes for agreed closed-bar rules with explicit memory and precedence | Same-bar stage composition, sweep meaning and reset/retest semantics still need decisions |
| Trade eligibility | Explain the first failed lifecycle/entry gate on every candidate bar | Retest geometry alone does not establish confirmation, zone/session eligibility or risk approval |
| Execution | Align modeled entry/fill/SL/TP behavior to a declared execution contract | Candle OHLC alone cannot establish all intrabar ordering, native tick timing, spread, slippage, latency or actual fills |
| Profitability | Measure recorded after-cost outcomes and validate a frozen candidate on unseen data | Matching a historical candle pattern cannot establish an edge or guarantee a profitable trade |

OHLC charts do not support moving an entry backward to a favorable earlier price after observing the later move. A state drawn at a bar-open label may require that bar's close: nominal M15 availability is 15 minutes later. Actual receipt, decision and fill times require their own evidence.

## Recorded findings

1. **6 July 22:30 UTC, RANGE → SWEEP SHORT.** High 4168.49 exceeds frozen upper 4167.70; close 4167.34 returns below it. Reference is the M15 structural envelope, not the separate H4 parent range. This is state bias, not an order.
2. **23:45, SWEEP → DISPLACEMENT.** Bearish body 4.62 passes 1.2 × absolute ATR; body ratio 0.6875 passes 0.65; range 6.72 passes the actual configured 1.0 × ATR. Sweep age is 5 engine bars, distinct from the pipeline's sweep-history field. YAML notes quote 1.5 for the range multiplier and omit the direction gate; those notes require correction in a future implementation pass.
3. **7 July 00:00, DISPLACEMENT → EXPANSION.** Close 4156.15 extends 1.29 below displacement close 4157.44, exceeding configured 0.3 × current absolute ATR = 1.08364286. An engine docstring quotes 0.2; that comment does not describe the configured run.
4. **00:15, EXPANSION → RANGE.** Close 4159.91 gives back 2.47 / 4.62 = 53.4632% of the displacement body, exceeding the inclusive 50% reset. Reset boundary is 4159.75. The newly seeded range [4152.06,4168.49] must not replace the old setup references in this calculation.
5. **Reset/retest conflict.** With reset first, a 50% invalidation restricts the same-clock 30–70% pullback band to [30%,50%). At that candle, the original swept-edge band [4165.867,4167.30593] and the alternative displacement pullback band [4158.826,4160.674] are different objects.
6. **75% research candidate.** Full 30–70% pullback geometry is reachable; the recorded research run reaches RETEST at 00:15. At 00:30, extension reset clears RETEST before confirmation entry. The subsequent falling candle does not constitute a booked profit. The configured entry semantics are approval_bar_close; retest-price/resting-order entry is a separate contract.
7. **01:00 RANGE reseed and 01:30 RANGE → SWEEP LONG.** Low 4132.30 pierces frozen lower 4137.97 and close 4142.20 reclaims it. However, the prior 01:15 low is 4125.77. The engine recognizes a frozen-range reclaim, not a fresh low relative to that preceding candle. Whether that matches the intended liquidity event remains open.
8. **Same-bar sequencing.** The 01:30 candle body 9.50 exceeds a displacement minimum of 8.46771. If separately tested as a SWEEP candidate it passes displacement geometry, but the constructor consumes it as the RANGE-arrival sweep event. It is not a recorded displacement. Allowing multiple stages on one bar changes the strategy contract and does not itself establish a later valid entry.
9. **No eligible buy in the 01:30 setup.** All 13 later displacement candidates fail. At 05:00, the recorded clock change resets SWEEP at age 14, below the 20-bar limit. Displacement, expansion, retest and confirmation never form. Entry, SL and TP are unavailable. The 05:15 LONG sweep is the next episode boundary; it has not been reviewed in this document.
10. **Eight bounded development trials.** Four variants on 2,300 and 6,559 previously inspected bars: swept-edge/50% control, pullback/50%, pullback/75%, pullback/100%. Every pullback variant produced zero trades on both windows. The swept-edge baseline produced zero trades in the first window and one stopped trade, −1.0751R after recorded costs, in the second. No profitable candidate was established or promoted. Account-C and other gates were retained.
11. **Reporting and certification gaps.** Reset reason strings hardcode percentages/extension labels despite configurable thresholds. L2 proof is absent on the reviewed rail. Native price/volume/clock provenance and global consumer certification remain incomplete. Engine source changed after the original replay; helper/config hashes and the later fresh baseline provide scoped evidence, not blanket approval of the current repository.

## Decisions required before code changes

| Question | Required declaration | Why chart matching alone is insufficient |
|---|---|---|
| What counts as a sweep? | Frozen-range reclaim, fresh rolling-extreme sweep, or separate named profiles | Both may look like wick rejection while measuring different references |
| Can one candle found multiple stages? | One consuming transition per arrival bar, or explicitly permitted ordered same-bar composition | A visually strong reclaim cannot silently bypass displacement/expansion rules |
| Which retest reference? | Swept edge or signed displacement pullback; preserve distinct identities | Their bands differ materially in the traced case |
| Which reset threshold and precedence? | Explicit inclusive invalidation outside any fully admitted retest band; define behavior during pending confirmation and clock changes | Changing 50% to 75% makes geometry reachable but does not create an entry |
| What happens on directional extension during confirmation? | Entry expiry/cancellation versus continued eligibility, with a named reason | A favorable price move can occur before the selected entry model has permission to fill |
| What is the entry time and zone reference? | Confirmation-close or a separately modeled retest/resting entry; old-range versus displacement reference | Switching either changes the strategy and its risk exposure |

## Maximum sensible implementation alignment

1. Freeze the intended measurement and lifecycle contracts first, including unavailable-input behavior. Keep the EMA/logistic proposal separate from the CRT rail.
2. Inject the same named references, FM meanings, configuration values and timing contracts into engine, constructor/resolver, planner and chart. Avoid duplicate local equations and implicit defaults.
3. Preserve immutable founding memory; emit actual thresholds, availability times, first failed guards, reset cause and entry/fill basis. Never derive pre-reset direction from cleared post-reset state.
4. Use independently specified boundary/lifecycle cases and the retained real-bar cases to compare expected outcomes with runtime and chart. Reusing one function twice is insufficient independent validation.
5. Keep account-C risk, costs, session and stop validity explicit. Missing or nonfinite dependencies are unavailable with a reason; warmup is not a valid zero signal.
6. Only after the design is agreed, implement the structural changes together and evaluate the frozen candidate on preregistered unseen data. GPU/profitable-zone work remains a later phase.

This can make the chart an auditable explanation of every coded decision under the agreed data contract. It cannot make every visually attractive candle a valid trade, recover unknown intrabar execution from OHLC, or guarantee profit.

## Retained evidence

- [Original and 75% reset adjudication, equations and all trial results](../../results/first_transition_review/xau_first_transition_20261103_181439/policy_adjudication.md)
- [Next LONG sweep, thirteen failed candidates and expected-entry equation](../../results/first_transition_review/xau_first_transition_20261103_181439/next_sweep_review.md)
- [Eight trial records and source binding](../../results/first_transition_review/xau_first_transition_20261103_181439/threshold_research/comparison.json)
- [Original chart](../../HtmlArtifacts/xau_traced_policy_chart.html), [75% research chart](../../HtmlArtifacts/xau_pullback_r75_chart.html), [continued candle chart](../../HtmlArtifacts/xau_next_sweep_chart.html)
