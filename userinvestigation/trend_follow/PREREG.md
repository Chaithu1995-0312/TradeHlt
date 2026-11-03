# Pre-registration — BTCUSDT Donchian trend-following, two exits (2026-11-01)

Written before any outcome of this study was computed. User: "Trend-following exits" (after the
unused-FM scan). Scoping of stop size, cost and breakout counts was done on 2026-10-31 (counts only,
no outcomes).

## Data
- `data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` via `corpus_store.load` (sha 73777a93…).
- D1 and H4 candles from `research.resample`; ATR = `atr_14_raw` (FM-074) from
  `FeaturePipeline(timeframe=D1|H4)`.
- Design: entries whose candle closes in [2020-01-01, 2025-01-01). Holdout [2025-01-01, 2026-10-09),
  run once, only for rules that pass every design gate.

## Entry (same for both exits)
- Long: the candle closes above the highest high of the previous 20 candles. Short: closes below the
  lowest low of the previous 20 candles. Only a fresh breakout counts (the previous candle was not a
  breakout in the same direction).
- Entry at that candle's close. Stop = 2 × `atr_14_raw` from the entry.

## Exits
- **Exit A (account rule):** TP2 at 2R, no partial; time limit 30 candles. Walked on M15 children
  with `multi_tp_walk` (stop first when a candle touches both).
- **Exit B (research only, no target):** exit at a candle's close when it closes beyond the opposite
  10-candle channel (long: close below the lowest low of the previous 10 candles; short: mirror), or
  at the original stop (checked on M15 children, filled at the stop price), or at the close of the
  250th candle. Exit B breaks the TP2-only hard rule (2026-10-29) and cannot be traded unless the user
  changes that rule; it is measured to show whether letting winners run would change the result.

## Money (both exits)
- Cost 0.10% fee + 0.01% slippage per side (22 bps round trip). Funding 0.01% of position value per
  8 hours held, charged on longs and shorts (perpetual, conservative).
- Account A: lots sized on stop distance + round-trip cost so a full stop loses at most ₹30,000
  (fees inside). Skip the alert if TP2 at 2R cannot net ₹30,000 after cost and 31.2% tax (same
  admission for both exits, so they trade the same signals); a skipped alert does not block.
- One position at a time per (timeframe, exit), long and short sharing the slot.
- 1R = ₹30,000 all-in; 31.2% tax on each winning trade.

## Rules and gates
Four rules: {D1, H4} × {Exit A, Exit B}. Long and short are reported separately but gated together.
Design gates (all must hold):
1. n ≥ 30 trades.
2. ₹ net after cost, funding and tax > 0.
3. Mean R > 95th percentile of 200 random-direction draws on the same entries (seed fixed per rule).
4. Mean R > always-long on the same entries.
5. Benjamini–Hochberg q = 0.10 across the four rules; p = share of the 200 random-direction draws
   whose mean is at least the rule's mean (minimum 1/201).
6. Mean R > 0 in at least 3 of 4 equal time blocks of the design period.

Holdout pass: n ≥ 30, ₹ net > 0, mean R > random-direction p95. Nothing is re-tuned after any result.


## Addendum — holdout: long-only vs buy-and-hold (written 2026-11-01, before the holdout run)

User approved spending the holdout ("Yes, run holdout") after the descriptive design comparison
(`compare.py`). This is a new, post-design hypothesis; it is tested only on the holdout.

- Period: entries whose candle closes in [2025-01-01, 2026-10-09). Trades still open at the end of
  the data close at the last candle's close (exit A time limit / exit B cap).
- Rules: the four long-only rules, unchanged from the design comparison: {D1, H4} × {exit A TP2 at
  2R, exit B trend exit}. Same entries, stop, cost, funding, fees-inside sizing, admission and tax.
- Benchmark: buy-and-hold ₹1 lakh (the per-trade investment): buy at the first 2025 M15 close, sell at
  the last close in the corpus (2026-10-08), 22 bps, 31.2% tax on a final gain.
- Verdict per rule:
  - INSUFFICIENT if n < 30.
  - BEATS BUY-AND-HOLD if ₹ after tax > buy-and-hold ₹1 lakh after tax.
  - PROFITABLE if ₹ after tax > 0 (reported separately).
- Primary rules (account-compliant): D1 exit A and H4 exit A. Exit B rules break the TP2-only rule and
  are research only.
- One run: `compare.py --period holdout` refuses a second run (`results/holdout_long_only.json`).
