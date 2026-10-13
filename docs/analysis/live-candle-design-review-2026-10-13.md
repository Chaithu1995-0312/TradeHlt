# Live candle review and proposed entry specification — 2026-10-13

Status: PROPOSED research design. No strategy code, configuration, orders or production activation. This resolves the new hypothesis into conditional SHORT / NO_TRADE rules; it does not claim that every bearish candle should be shorted or that a live chart establishes profitability.

## Point-in-time evidence

Broker snapshot:2026-10-13 09:31:31 UTC /15:01:31 IST. TradingView M15/H4 captures were sequential around09:31–09:33 UTC. Their forming candles are excluded. The broker snapshot contains200 completed M15 candles and40 native completed H4 candles. A canonical ParentCandleBuilder projection of the M15 data independently matches the latest native H4 OHLC. RangeDetector.compute_atr supplies the closed-bar ATR; no alternate ATR implementation was introduced.

- Previous completed H4, broker04:00: high4196.48; low4150.65; close4195.64.
- Latest completed H4, broker08:00: open4195.64, high4200.53, low4183.56, close4186.44. It exceeded the preceding high and closed back below it, with a bearish body.
- Latest completed M15, broker12:15 (09:15 UTC), became available at12:30 broker /15:00 IST: O4186.87 H4187.06 L4182.87 C4183.15. Body3.72; canonical ATR14=5.379285714285678.
- Its preceding M15 close4186.87 was above4183.56; the latest close4183.15 is below it. This is a completed downward cross, not confirmation of a later retest.
- TradingView OANDA latest completed M15 close4183.18 and completed H4 low4183.555 corroborate the broad shape. They are a different provider, not identical broker ticks. No resolver/engine state-agreement claim is made.
- The quote captured at09:31:31 UTC was Bid4181.34 /Ask4181.45: spread0.11. This later quote is not substituted for the09:30 signal-time quote.

The raw MT5 epoch labels are ahead of observed UTC by10800.18seconds, consistent with the previously approved UTC+3 broker clock. This observational JSON is not a newly admitted backtest corpus or a replacement human clock declaration. Native H4 is corroborative only; the canonical parent projection is used for the design reference.

The TradingView sidecars preserve79 completed M15 and23 completed H4 candles in chronological order for context. No whole-chart ideal-trade count, future maximum target, or profitability estimate is inferred.

## Resolved direction and setup

Instrument XAUUSD; child M15; parent calendar H4. At a break decision, use only the latest fully completed H4 P and its fully completed predecessor Pprev. Require P.high>Pprev.high, P.close<Pprev.high and P.close<P.open. Freeze L=P.low; do not update this reference during the setup.

1. Establish a break when a completed M15 close crosses from at/above L to below L. This creates a candidate, not an order.
2. Require a strictly later completed M15 retest r with high_r>=L, close_r<L, close_r<open_r, and open_r-close_r>=the declared full friction threshold. A candle can wick above L and reject it; wick contact is not itself a thesis invalidation.
3. A closed reclaim close>=L cancels the current candidate. Expire an unfilled candidate when a new H4 parent closes, or the existing configured data-gap reset fires. A new qualifying break must establish a new identity; do not resurrect an old candidate.
4. Enter SHORT on the next executable quote after r closes. Recheck Bid<L, executable-side stop geometry, costs, legal size and risk. If these fail, cancel rather than chase. One order per break and one open position.
5. Otherwise NO_TRADE. A reclaim does not automatically become a LONG signal; a long sweep/reclaim hypothesis would require its own confirmation rules and separate validation.

At the captured cutoff there is no later completed retest bar. Therefore this specification yields WAIT / NO_TRADE at that cutoff. The latest forming candle is not used to manufacture confirmation. This is a candidate rule derived from a current structural situation, not a global strategy selection.

## Entry, stop and target linkage

Let A_r be the canonical absolute ATR14 of the completed retest, H_r its Bid high, s_r the spread declaration available at that decision, uE/uSL/uTP the adverse execution allowances, c the per-side commission, and q the declared adverse carry reserve per oz. The0.2 multiplier is reused from crt_engine.sl_atr_buffer; it is a transparent baseline, not a newly optimized value.

    SL_Ask = H_r + s_r + 0.2*A_r
    E = next_Bid - uE
    R = SL_Ask - E > 0
    cSL = uSL + 2*c + q
    cTP = uTP + 2*c + q
    Q = 1.5*(R+cSL) + cTP
    TP_Ask = E-Q

The short stop/target are evaluated on Ask. Adding spread when translating the Bid candle high to an Ask stop is a quote-side conversion, not a second cash fee. At the next quote, all levels and size are calculated before modeled admission and then frozen. A quote already at/beyond SL rejects the order. There is no post-fill widening and no extra ATR minimum in this first design.

The target rule is fixed before entry and depends only on declared costs, the known structural stop, and the executable quote. It replaces the undefined hindsight maximum-TP rule. It is a new fixed-net-RR target policy, not the existing SEM-039 frozen opposite-range target. Its price is calculable at quote admission; its future achievement is unknown.

For the existing intraday proxy, uE=uSL=uTP=0.09, c=0.04 and q=0. Thus cSL=cTP=0.17 and Q=1.5R+0.425. Symbolic verification gives (Q-cTP)/(R+cSL)=1.5 exactly. If protective/target slippage or carry differ, retain separate cSL/cTP rather than silently forcing them equal. Actual live fills require the recorded executable prices; all costs are charged once.

No numeric entry/SL/TP order is fabricated for the present chart, since the qualifying retest has not closed at the evidence cutoff.

## Friction and account admission

For a bearish Bid candle, the body filter is a proposed strength screen, not proof of a directional edge:

    body_min = declared full spread + uE + max(uSL,uTP) + 2*c

Historical baseline spread0.09 gives0.35USD/oz. The captured live spread0.11 gives0.37 as a sensitivity. Historical testing must use a frozen declared spread scenario if contemporaneous spread is unavailable; live decisions may use their contemporaneous observed spread. Do not backdate a later quote or substitute screenshot prices from OANDA for broker execution quotes. A fill-time cost recheck can reject an expanded-spread order.

With permitted loss B in INR, contract C=100oz/lot, FX F=84INR/USD and Llot lots:

    Llot*(R+cSL)*C*F <= B
    Rmax(Llot) = B/(Llot*C*F) - cSL

Fix the stop first; call canonical size_trade_lots with R+cSL, floor to0.01lots, reject below0.01 and cap at the existing strategy10lots. Preserve baseline account risk and compare the previously declared account A/B budgets separately: A30,000INR (30% allocation remains an assumption), B3,000INR. These are scenarios, not an allocation recommendation. Gap losses can exceed the ordinary budget.

## Trade lifecycle and handoff boundary

Once filled, keep the original L, SL and TP fixed. Hard SL/TP operate intrabar on the executable side, including the fill candle. If neither has fired and a later closed M15 candle reclaims L (close>=L), the SHORT thesis is invalid: schedule a market exit at the next executable quote, with market-exit costs. Do not claim an exit at a close that was already observed. SL wins ambiguous same-bar SL/TP touches under the existing conservative replay convention.

Retain the reviewed accounting principles: full-position exits, no hidden partial/trailing or journal-only stop widening; declared administrative/timeout exits use their actual modeled market quotes; carry is separately charged and its reserve explicit; unresolved end-of-data positions are reported rather than turned into invented wins. All recognized sessions remain admitted and are analysis labels. Setup expiry and data-gap safety are separate from a profitability-by-session filter.

Before coding, this standalone break/retest entry and fixed-net-RR target require their own explicit opt-in strategy/config declaration, canonical semantic registration and measurement identity. Do not relabel this as the existing frozen-sweep CRT hypothesis, reuse a future maximum target, or loosen native risk gates to obtain trades. The prior one-trade ATR comparison does not justify selecting an ATR floor. Freeze this specification before inspecting new validation outcomes; existing inspected periods are development data, not unseen proof.

[Raw broker/TradingView evidence and hashes](evidence/live-candle-design-review-2026-10-13/snapshot.json). [M15 capture](evidence/live-candle-design-review-2026-10-13/tv-m15.png). [H4 capture](evidence/live-candle-design-review-2026-10-13/tv-h4.png). [Live chart source](https://www.tradingview.com/chart/?symbol=OANDA%3AXAUUSD&interval=15). [Reviewed cost declaration](../../configs/research/reviewed_lifecycle_20261013.json).
