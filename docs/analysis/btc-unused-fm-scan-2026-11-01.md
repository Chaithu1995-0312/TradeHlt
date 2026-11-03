# Unused-FM parallel scan on BTCUSDT H4 / H1, account A — 2026-11-01

Point-in-time study. User: "You prepare that we can generate on unused FM parallel", then
"BTCUSDT first". Design: `docs/implementation_plan/unused-fm-parallel-scan-design-2026-11-01.md`.
Rules, money and gates fixed in `userinvestigation/fm_scan/PREREG.md` before any outcome.

- Code: `userinvestigation/fm_scan/fm_scan.py` (grammar, walk, money, controls, gates), `run.py`
  (stages features → prefix → labels → design → holdout, process pool over FMs, holdout lock),
  `test_fm_scan.py` (9 pass). Output: `userinvestigation/fm_scan/results/`.
- Data: `data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` (sha 73777a93…, 237,255 M15 bars),
  H4 14,758 / H1 59,241 candles, features from `FeaturePipeline(timeframe=H4|H1)`.
- Money: account A, fees inside the ₹30,000 stop, TP2 at 2R only, stop 2 × ATR14, 20-candle time
  limit, 22 bps round trip, alerts that cannot net ₹30,000 are skipped without blocking.
- No backtest logs; whole run (features excluded) ≈ 1 minute on the process pool.

## Candidates and lookahead check
12 FMs no strategy reads: FM-045 swing_high, FM-046 swing_low, FM-069 displacement_flag,
FM-002 candle_range, FM-003 upper_wick, FM-004 lower_wick, FM-005 total_wick, FM-040 true_range,
FM-084 trend_strength_raw, FM-052 session, FM-083 change_of_character, FM-068 rsi_state.
Prefix check on H4 (three cut-off points, 299 candles each): **0 mismatches on all 12**, so none
looks ahead (`results/prefix_check.json`).

## Design 2020–2024 (98 rules, 105,522 trades)

| Gate | Rules passing (of 98) |
|---|---|
| n ≥ 30 | 98 |
| ₹ net > 0 after cost and tax | **0** |
| Beats random entries (95th pct) | 5 |
| Beats always-in (drift) | 41 |
| Benjamini–Hochberg q = 0.10 | **0** (smallest p 0.019; rank-1 threshold 0.0010) |
| Positive in ≥ 3 of 4 time blocks | 3 |
| **All gates** | **0** |

Always-in baseline (every admitted candle, design period): H4 long +0.013R, H4 short −0.101R,
H1 long −0.090R, H1 short −0.125R.

Best rule per group:

| Group | Best rule | Mean R | Random 95th pct |
|---|---|---|---|
| H4 long | swing_low (FM-046) true, n 605 | +0.051 | +0.073 |
| H4 short | change_of_character = −1 (FM-083), n 148 | +0.002 | −0.004 |
| H1 long | rsi_state = 1 (FM-068) | −0.020 | −0.018 |
| H1 short | rsi_state = −1 (FM-068) | −0.047 | −0.049 |

**Verdict: no rule passes. Holdout 2025-01-01 → 2026-10-08 stays unspent; `run.py holdout`
refuses.**

## Reading
- 14 rules are positive in R, all H4 long or ≈0, and every one is below its random-entry control:
  random long entries in the same months do as well or better, so the positives are BTC's rise
  over 2020–2024, not the FM.
- Positive R is not positive money: the best rule (+0.051R, 605 trades, 47% winners) sums
  +30.7R before tax but −62.3R after 31.2% tax on each win (−₹18.7 lakh), because wins are taxed
  and losses are not. A rule needs roughly +0.15R per trade before tax to break even here.
- H1 is worse than H4 throughout (cost per trade is larger on the narrower stop).
- Consistent with F-086 (features carry information but not profit, gold M15) — now on BTC H4/H1
  for FMs that study did not cover.
