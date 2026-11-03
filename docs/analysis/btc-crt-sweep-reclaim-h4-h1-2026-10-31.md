# CRT sweep-and-reclaim on BTCUSDT H4 / H1 ranges, account A — 2026-10-31

Point-in-time study. User: "Go with BTCUSDT and 10 lakh account and 4hr and 1hr ranges", rule (a)
sweep-and-reclaim, cost 0.10%/side + 0.01% slippage, design 2020–2024, holdout 2025 → 2026-10-08.
Rule, money and gates fixed in `userinvestigation/btc_crt_range/PREREG.md` before any outcome.

- Code: `userinvestigation/btc_crt_range/crt_range.py` (rule), `run.py` (runner, per-arm holdout lock),
  `test_crt_range.py` (4 pass). Output: `results/design.json`, `results/design_trades.csv`.
- Data: `data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` (sha 73777a93…, 237,255 M15 bars), H1/H4
  built with `research.resample`. No backtest, no logs.
- Sizing note: ₹30,000 at the stop with ~1% stops means notional well above the ₹1 lakh investment,
  i.e. a leveraged venue (perpetual/CFD); funding not modelled. Spot-only, the ₹30,000 minimum net is unreachable.

## Design 2020–2024

| | H4 arm | H1 arm |
|---|---|---|
| Signals / taken (one at a time) / admitted | 3,818 / 2,254 / 1,888 | 15,418 / 8,930 / 4,771 |
| Rejected (TP2 net < ₹30,000) | 366 | 4,159 |
| TP2 / stopped / timed out | 495 / 1,084 / 309 | 1,099 / 2,496 / 1,176 |
| TP2 win rate (need 42.1%) | 26.2% | 23.0% |
| Median stop distance | 1.03% of price | 0.69% of price |
| Mean R gross | +0.008 | +0.029 |
| Mean cost in R | 0.238 | 0.320 |
| **Mean R net** | **−0.230** | **−0.291** |
| Account A INR net | −₹2.21 crore (−₹11,685/trade) | −₹6.17 crore (−₹12,942/trade) |
| Random side, same entries: median / 95th pct | −0.243 / −0.203 | −0.313 / −0.285 |
| Same entries, always long | −0.245 | −0.327 |
| Every year 2020–2024 | negative (−0.19…−0.31) | negative (−0.25…−0.35) |

**Gate to holdout: NOT met on either arm.** Holdout 2025-01-01 → 2026-10-08 unspent; `run.py
--period holdout` refuses.

## Reading
- Direction information is tiny: the rule beats a random side by ~+0.01R (H4) / ~+0.02R (H1) — not
  enough to clear even the random control's 95th percentile.
- Cost dominates: 0.22% round trip divided by a ~0.7–1.0% stop = 0.24–0.32R every trade, ten times
  the gross edge. Even perpetual taker fees (~0.05%/side) would cost ~0.1–0.15R — still several times
  the edge. Wider stops shrink cost in R but the gross edge does not grow with them here.
- Consistent across five years and both directions, so this is not one bad regime.
