# Binance BTCUSDT spot: current-account feasibility bound

Account B: capital INR 100,000; investment cap INR 10,000; minimum net target INR 3,000.
Tax in the equation: 31.2%. Required rise before fees: 43.6047%.

Of 4380 H4 bars in the two-year window, 4340 have a complete next-40-bar horizon; the final 40 are excluded.
The best possible future high gives 30.3554% from the 2024-11-05T16:00:00 close, or INR 2,088.45 after configured tax before costs.
Entry bars capable of meeting the minimum: 0; among 47 original hindsight-zone bars: 0.

No long strategy entering at a bar close can complete a minimum-qualified profitable exit within this horizon under these cash allocation rules. This does not supply an admission denominator or strategy win rate.

## Limits
- Optimistic upper bound over every close entry, not a strategy backtest or admission count.
- Fully funded long position limited to configured investment; no borrowing, leverage or new short position.
- Perfect exit at the highest subsequent high, no stop-first penalties, no lot rounding, zero fees/spread/slippage.
- Zero costs are an upper-bound assumption only, never a measured zero or permission to book trades.
- Uses the configured tax-on-positive-profit and constant quote conversion basis, not advice on actual taxes.
- Current exchange filters are dated evidence, not a reconstruction of historical rules.
- Targets beyond observed highs may be admitted in principle and then lose or time out; this bound does not claim zero admissions.
- Does not measure strategy profitability, other horizons, other markets or other position allocation rules.
