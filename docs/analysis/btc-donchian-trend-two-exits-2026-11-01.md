# Donchian trend-following on BTCUSDT D1 / H4, two exits, account A — 2026-11-01

Point-in-time study. User: "Trend-following exits". Rules, money and gates fixed in
`userinvestigation/trend_follow/PREREG.md` before any outcome.

- Code: `userinvestigation/trend_follow/trend.py` (entries, exit B walk, funding), `run.py`
  (process pool over the 4 rules, holdout lock; reuses the unused-FM scan's corpus loader, H4
  features, TP2 walk and fees-inside sizing), `test_trend.py` (5 pass). Output: `results/`.
- Entry: fresh close beyond the previous 20-candle high/low. Stop 2 × ATR14. Exit A = TP2 at 2R,
  30-candle limit (account rule). Exit B = no target, close beyond the opposite 10-candle channel
  or the original stop, 250-candle cap (research only: breaks the TP2-only hard rule).
- Money: account A, fees and slippage inside the ₹30,000 stop, 22 bps round trip, funding 0.01%
  per 8 h on both sides, 31.2% tax on each win, TP2 minimum-net admission for both exits.

## Design 2020–2024

| Rule | Trades | Mean R | ₹ after tax | Random-side p95 | Always long | 6 gates |
|---|---|---|---|---|---|---|
| D1 · exit A (TP2) | 71 | +0.258 | +₹50,646 | +0.236 | **+0.262** | fails "beat always-long" only |
| D1 · exit B (trend) | 46 | +1.962 | +₹16.3 lakh | +2.891 | +3.121 | fails random, always-long, BH |
| H4 · exit A (TP2) | 402 | +0.058 | −₹15.6 lakh | +0.009 | +0.026 | fails ₹, blocks |
| H4 · exit B (trend) | 279 | +0.290 | +₹2.1 lakh | +0.289 | +0.397 | fails always-long |

**No rule passes every gate. Holdout 2025-01-01 → 2026-10-08 stays unspent; `run.py holdout`
refuses.**

By side (mean R, ₹ after tax):

| Rule | Long | Short |
|---|---|---|
| D1 · A | 48 trades, +0.363, +₹1.48 lakh | 23 trades, +0.038, −₹0.97 lakh |
| D1 · B | 26 trades, +3.693, +₹18.6 lakh | 20 trades, −0.287, −₹2.3 lakh |
| H4 · A | 228 trades, +0.140, −₹4.4 lakh | 174 trades, −0.050, −₹11.2 lakh |
| H4 · B | 147 trades, +0.624, +₹11.5 lakh | 132 trades, −0.083, −₹9.5 lakh |

## Reading
- Every positive number comes from the long side in a market that rose about 13× over the design
  period. Taking the same breakout entries always long beats the real rule in all four cases, so
  the breakout's direction adds nothing beyond "be long BTC". Shorts lose on every rule.
- Exit B's +₹16.3 lakh on D1 is one trade: the 2020-10-11 breakout held 165 days (+72R, ₹15 lakh).
  The top three trades are 98% of its total R. It is the 2020–21 bull run, not a repeatable edge.
- D1 exit A (the account rule) is the closest: it beats random sides, passes the BH and time-block
  gates and is ₹-positive, but by only ₹50,646 over five years on a ₹10 lakh account, and it does
  not beat always-long (+0.258 vs +0.262).
- H4 exit A beats both controls in R (+0.058) but loses ₹15.6 lakh after tax: a small pre-tax edge
  is erased by tax on each win, as in the unused-FM scan.
- Any long-only variant would be a new hypothesis chosen after seeing this data; only the holdout
  could test it, and D1 has roughly 20–25 long breakouts there (below the n ≥ 30 floor).

## Addendum — long-only vs buy-and-hold (same day, descriptive)

User: "Long-only vs buy-hold". Chosen after the design results, so it grants nothing; the holdout is
untouched. `userinvestigation/trend_follow/compare.py` → `results/long_only_vs_buy_hold.json`.
Long-only = the same breakout entries with shorts removed (shorts no longer take the slot).
Buy-and-hold = buy at the first 2020 M15 close (7,181), sell at the last 2024 close (93,576), 22 bps
cost, 31.2% tax on the final gain. Drawdowns for the rules are on closed trades.

| 2020–2024 | Trades | ₹ after tax | Worst drawdown | Notes |
|---|---|---|---|---|
| D1 long · TP2 (account rule) | 49 | +₹1.18 lakh | −₹1.86 lakh | best single trade ₹39,947 |
| D1 long · trend exit (research) | 26 | +₹18.6 lakh | −₹1.89 lakh | one trade = ₹14.95 lakh |
| H4 long · TP2 | 235 | −₹5.38 lakh | −₹7.48 lakh | |
| H4 long · trend exit (research) | 154 | +₹11.0 lakh | −₹4.97 lakh | |
| Buy-and-hold ₹1 lakh | 1 | +₹8.28 lakh | −₹7.20 lakh (2022-11-22) | never below the purchase price |
| Buy-and-hold ₹10 lakh | 1 | +₹82.8 lakh | −₹72.0 lakh | |

By year, ₹ (rules after tax, buy-and-hold ₹1 lakh before tax): 2022 was negative for everything
(D1 TP2 −1.86 lakh, H4 trend −4.01 lakh, buy-and-hold −4.37 lakh).

Reading: under the account rules (TP2 only, ₹30,000 stop) the best long-only rule made ₹1.18 lakh
in five years; holding ₹1 lakh of BTC made ₹8.28 lakh after tax, about 7× more, with no rule at
all. Only the research-only trend exit beats buy-and-hold ₹1 lakh, and that is one 2020–21 trade.
Buy-and-hold breaks the ₹30,000 stop rule in spirit (it gave back ₹7.2 lakh from its peak), so it
is a benchmark, not an account-compliant strategy.

## Holdout 2025-01-01 → 2026-10-08 — long-only vs buy-and-hold (pre-registered, run once)

Pass rule fixed in the PREREG.md addendum before the run; `results/holdout_long_only.json` locks it.
BTC fell from 93,656 to 81,754 (−12.7%) over the holdout.

| Holdout | Trades | ₹ after tax | Worst drawdown | Verdict |
|---|---|---|---|---|
| D1 long · TP2 (account rule) | 14 | −₹1.70 lakh | −₹1.87 lakh | INSUFFICIENT (n < 30), not profitable |
| D1 long · trend exit (research) | 12 | −₹1.46 lakh | −₹1.81 lakh | INSUFFICIENT, not profitable |
| H4 long · TP2 (account rule) | 81 | −₹6.75 lakh | −₹7.36 lakh | does not beat buy-and-hold, not profitable |
| H4 long · trend exit (research) | 65 | −₹5.01 lakh | −₹6.69 lakh | does not beat buy-and-hold, not profitable |
| Buy-and-hold ₹1 lakh | 1 | −₹12,928 | −₹70,599 (2026-07-01) | benchmark |

**Verdict: no long-only breakout rule beats buy-and-hold on unseen data, and none makes money.**
In a falling year, timing entries with ₹30,000-risk trades lost 10–50× more than simply holding
₹1 lakh. The BTCUSDT holdout is now spent for this family.
