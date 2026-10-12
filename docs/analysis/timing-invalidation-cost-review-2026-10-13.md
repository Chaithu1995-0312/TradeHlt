# Timing, invalidation and execution-cost design — 2026-10-13

**Conclusion:** The previous synthetic cost assumptions are much more punitive than the repository's declared historical demo calibration. That does not establish current broker costs. The net-RR equation is correct, but its inputs are not sufficiently calibrated to serve as a primary live-profitability estimate. More importantly, both late setups had already breached a proposed sweep-based invalidation before their retests.

Scope: source audit and causal prior-breach trace, using the same frozen snapshot and 2300 saved candles as [the comparison](entry-stop-comparison-2026-10-13.md). No production behavior or settings changed. No new cost-adjusted strategy P&L is claimed.

## 1. What was charged

All price-unit costs below are USD/oz, not INR or USD per lot.

| Component | Previous comparison | Historical component model in code |
|---|---|---|
| Full round-trip spread | 0.0002 × entry reference; about 0.80 near price4000 | 0.09 total, from half-spread0.045 per leg |
| Entry slippage | 0.05 × decision ATR, deterministic mean of uniform0..0.1ATR | 0.09 proxy from measured stop median |
| Exit slippage | 0.05 × decision ATR on EVERY exit | 0.09 on STOP only; zero on limit-style TP |
| Commission | Excluded / unmeasured | 0.04 per leg, 0.08 total |
| Carry | Excluded / unmeasured | Factory leaves swap UNKNOWN; profile contains historical demo values |

Across the thirteen early displacement entries, previous full round-trip price cost was min1.22536, median1.41821, max1.66091. The historical factory returns 0.35 on STOP and 0.26 on its limit-style TP convention, excluding overnight carry. The previous median is **4.05 times** that stop estimate and **5.45 times** that TP estimate. It is not the separate generic 12bps research model; that flat model was not used in the comparison.

At reference price4000 and ATR10, the previous cost is 0.8 spread +1.0 mean round-trip slippage =1.8, versus historical0.35/0.26. ATR-scaled slippage conflates market volatility with execution quality unless fitted against actual fills. Keep it as a declared stress/proxy scenario until calibrated; do not silently treat it as observed execution cost.

The code model's asymmetry is an assumption about the exit order. A target implemented by a market-close request must have market-exit slippage; a resting limit assumption must not be automatically assigned to every MT5 Take Profit. MT5 documents TP/SL activation using Bid for LONG and Ask for SHORT and refers to their corresponding market operation. Actual broker/order behavior must be established. [MetaTrader5 order documentation](https://www.metatrader5.com/en/terminal/help/trading/general_concept).

Likewise OTC charts use Bid quotes, while trades use Bid/Ask. The one-price OHLC replay plus symmetric cost adjustment cannot fully reconstruct side-specific SL/TP triggers. [MetaTrader5 price-data documentation](https://www.metatrader5.com/en/terminal/help/trading_advanced/price_data).

## 2. Historical calibration is conditional evidence

The DRAFT metals profile records:
- Date2026-08-06, ICMarketsSC-Demo (Raw Trading Ltd), DEMO.
- STOP slippage median0.09, n=7 near-market stop fills; p90=0.32.
- MARKET fills n=0: entry slippage0.09 is explicitly PROXY_FROM_STOP.
- Historical swap long=-0.56014 / short=+0.38338 USD/oz/night. Current carry, rollover rules and multiplier applicability are unverified.
- Source manifest path and SHA-256 are copied into the trace. That manifest is absent in both the isolated and shared checkouts.

The factory's MEASURED flag is a declaration in code, not a new verification of the missing raw evidence or a funded-account calibration. Two tests that depend on the real manifest skip for exactly that absence. Do not promote 0.09 as a well-estimated live tail, nor multiply p90 values into an invented joint-confidence guarantee.

Another gap: ComponentCostModel currently treats TIMEOUT like a non-stop exit and therefore returns0.26. If timeout means a market close, the design must classify that separately and calibrate its exit slippage. It must not quietly inherit the limit-exit cost.

## 3. Net-RR: no double counting in the comparison

The prior ledger embeds entry costs in filled entry and deducts exit costs once. Reconcile its P&L as:

    net price move = direction × (exit_reference - entry_reference)
                     - entry_cost - exit_cost

It does not then subtract an additional flat research-cost haircut. The printed cost column is disclosure, not a second deduction.

Let E0 be a common quote reference, R0 the quote-to-structural-stop risk distance, Q0 the quote-to-target reward distance, cL total costs on the losing path and cW total costs on the winning path:

    NetRR = (Q0-cW)/(R0+cL)
    Q0_min = 1.5(R0+cL)+cW

Costs reduce a win AND enlarge a loss; accounting for those two alternative outcomes is not charging the same trade twice. Compare this with reporting net profit divided by gross stop risk: that is a different denominator and must have a different name.

Exact numerical check, LONG reference4000 and raw structural stop3995 (R0=5):
| Basis | cL | cW | Required quote reward Q0 | Target |
|---|---:|---:|---:|---:|
| Previous mean assumptions, ATR10 | 1.80 | 1.80 | 12.000 | 4012.000 |
| Historical demo/proxy, limit-style TP | 0.35 | 0.26 | 8.285 | 4008.285 |

For the second row, ordinary net loss=5.35 and net target profit=8.025: exactly1.5. These are sensitivity examples, not observed trades or an activated target rule. A filled entry differs from E0; do not mix their distances.

For actual broker fills, spread/slippage are already represented in the entry and exit prices. Book direction×(exit_fill-entry_fill)×contract×lots×FX, then explicit fees/carry once. Do not deduct spread, a slippage estimate, or an already-realized gap again. If prices are Bid-based, include the correct Ask side once; do not silently treat Bid as midpoint.

## 4. Prior invalidation changes the interpretation

The trace walks only bars after displacement and up to the retest, using ExecutionEngine.stop_price. It checks both:
1. Frozen level using ATR at displacement confirmation.
2. Current decision-ATR level, matching the engine helper's present calculation.

| Episode | Direction | Sweep-based first closed breach | Frozen invalidation | Breach close | Later retest |
|---|---|---|---:|---:|---|
| D-596 | SHORT | July15 15:45 | 4063.24829 | 4067.82 | July15 17:15 |
| D-1014 | LONG | July23 16:00 | 4042.86457 | 4040.90 | July24 11:15 |

Times are the saved feed's bar-open timestamps. A breach becomes known at that bar's close,15minutes later. Both frozen and current-ATR calculations breach before both retests. Displacement-based levels breach as well; full wick/close traces are saved.

Thus, under persistent close-based sweep invalidation, both late RETEST and soft-score entries would be ineligible. The two soft-score/sweep wins in the prior comparison are outcomes of deliberately permissive counterfactuals, not evidence that the original setup survived. Its early-entry rows are not removed by this retrospective audit; do not erase a trade already filled before a later breach.

Why source allows this: ResetLogic returns early when the reset clock changes during EXPANSION/RETEST, before ordinary retrace/extension resets. This protection is intentional in the source. The frozen setup.retest_stop_guard is false. Existing limits are495 expansion bars/124hours; both retests,51 and253bars after displacement, are below those caps. RETEST is evaluated before the expansion expiry branch, so expiry also needs an explicit precedence decision. Do not call a long wait invalid merely because its duration looks large, or reuse the20-bar SWEEP-age gate as an invented expansion-age limit.

## 5. Proposed design, ready for implementation review

This is a proposal, not an accepted market-meaning contract or a production change.

| Decision | Proposed rule and purpose |
|---|---|
| Setup identity | Keep the founding sweep and displacement timestamps/direction immutable. A new sweep+displacement creates a new setup, not resurrection of the old one. |
| Structural invalidation | For this hypothesis, use the saved sweep extreme plus/minus the declared buffer, with ATR frozen at displacement confirmation. Record the level and ATR. A tighter displacement stop is an execution hypothesis, not automatically the definition of the market idea. |
| Before entry | A CLOSED candle at/through structural invalidation latches the setup invalid. A later bounce cannot clear that flag. Pre-entry wick breaches remain separately recorded diagnostics under this close-based proposal. |
| Clock changes | Preserve context across the clock change without skipping price invalidation or declared expiry. Clock persistence and immunity to invalidation are different choices. |
| Expiry | Use separately declared stage limits; check any enabled expiry BEFORE founding RETEST or accepting an order. Keep current limits for the first controlled audit; no age threshold selected from two outcomes. |
| Entry availability | Accept only after required closed-bar confirmation and eligibility checks. Fill at the next executable quote, never an earlier retest close after later approval. Pending/resting orders require their own fill/expiry path. |
| Pre-fill checks | Recheck setup validity, session/parent/objective gates and correct-side SL/target at submission and fill. A gap or drift that breaks geometry/RR rejects or cancels, with a reason. |
| SL after fill | Freeze the actual executable SL and use the SAME SL in risk sizing, exit triggering and journaling. A live stop triggers on the correct executable-side quote; do not wait for a bar close once the order exists. |
| Stop adjustment | Any approved adjustment before filling recomputes lots and target. After filling, no implicit widening to rescue a trade; a declared stop policy owns any change. |
| Target admission | Prefer a reachable structural target. Admit only when its modeled net RR clears1.5; do not manufacture a further target solely to satisfy arithmetic. |
| Audit result | Preserve invalidated/expired/unfilled/rejected setups in coverage. State validity, order eligibility and economic outcome are separate fields. |

Suggested causal eligibility expression:

    alive_t = alive_(t-1) AND NOT closed_breach_t AND NOT declared_expiry_t
    submit_t = alive_t AND confirmed_t AND execution_gates_t
               AND valid_geometry_t AND planned_NetRR_t>=1.5

Rearming requires a new founding event and setup identity. The initial alive flag begins at formation; it is not inferred from future profit. Validate this on the two known breach sequences before any economic comparison. A new integrated replay is required to measure downstream state/trade changes from implementation.

## 6. Cost tracing contract

For each leg retain:
- Setup/order/fill identifiers; decision available_at; submission and fill timestamps.
- Instrument, broker/account class, order type/execution mode, requested price, Bid/Ask snapshot and quote age, actual fill, volume, contract size and FX.
- Signed adverse/favorable slippage in PRICE units and its requested-price versus arrival-quote reference. Do not count natural signal-close-to-next-open movement as broker slippage.
- Spread provenance and quote basis, commissions, swap and charged rollover nights/multipliers.
- Exit reason: stop market, resting limit, TP-triggered market, timeout market, cancellation.
- Component source status: observed, historical proxy, unmeasured or stress; missing actual costs remain UNKNOWN.
- Planned ordinary loss, stress loss and realized loss; show gaps separately, while ensuring the realized gap is booked only once.

Use an order-specific central cost authority. Primary diagnostics should show gross geometry, declared historical/proxy net and a separately labeled stress net. Actual-fill costs replace those assumptions when available. The ATR-based cost scenario may remain useful as stress; the historical demo estimate may understate live gaps, latency and overnight funding. Neither is automatically truth.

Loss budgeting should use a declared conservative execution allowance appropriate to the order, while reporting that gaps can exceed it. A mean-slippage risk budget is an expectation, not a maximum-loss guarantee. Keep netRR1.5 defined as net target profit divided by net ordinary loss; do not lower the denominator to make a candidate pass.

## Verification and evidence

- Same2300-row data hash and frozen source/config as the previous comparison.
- Both episodes breach both anchors, under both frozen and current ATR, before retest: asserted.
- Exact rational arithmetic verifies both netRR examples.
- Canonical component-cost/gap tests:24passed,2skipped because the original calibration manifest is absent. No live-calibration claim.
- [Trace and source hashes](evidence/timing-invalidation-cost-review-2026-10-13/trace.json).
- [One-off calculation transcript](evidence/timing-invalidation-cost-review-2026-10-13/calculation-transcript.md).

No implementation, live order, production config edit or new profitability claim. The earlier comparison remains preserved with an interpretation notice linking here.
