# CRT sweep-and-reclaim on BTCUSDT, H4 and H1 ranges, account A — pre-registration

Written 2026-10-31 BEFORE any outcome was computed. User decisions (2026-10-31): BTCUSDT, account A
(₹10 lakh), H4 and H1 ranges, rule (a) sweep-and-reclaim, cost 0.10%/side + 0.01% slippage/side,
design 2020–2024, holdout 2025-01-01 → 2026-10-08. One rule per arm, no tuning.

## Data
`data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` (reviewed, binance_utc), read through the corpus SSOT.
H1/H4 candles are built from it with `research.resample.resample(candles, rule, calendar=corpus.calendar)`.
Design: signals with candle-2 close in [2020-01-01, 2025-01-01). Holdout: [2025-01-01, 2026-10-08], used once.
Caveat: Apr–Sep 2026 was used today for the CRT event-link and structural narrowing (other families).

## Rule (each arm: R = H4 or H1)
For consecutive closed R candles C1 (range: H1, L1) and C2:
- LONG if low(C2) < L1, close(C2) > L1, close(C2) < H1 and high(C2) <= H1 (swept low only, closed back inside).
- SHORT if high(C2) > H1, close(C2) < H1, close(C2) > L1 and low(C2) >= L1 (swept high only).
- Entry E = close(C2). Stop = sweep wick: LONG low(C2), SHORT high(C2). r = |E − stop| (skip r ≤ 0).
- TP2 = E + d·2r. TP2 final, no partial. Walk on the M15 bars after C2 with `multi_tp_walk`
  (partial 0, no trail, SL-first), horizon = 6 R-candles (H4: 96 M15 bars, H1: 24), timeout = mark to close.
- One position at a time per arm: a signal while that arm's previous trade is still open is skipped.

## Money (account A, research-only BTC spec — not written to any config)
- Account A from `capital_management.accounts.A` (₹10,00,000): stop budget = 10% × 30% = ₹30,000,
  min net = ₹30,000 after cost and 31.2% tax (`AccountRules`, `NetTargetPolicy`).
- Sizing `size_trade_lots(₹30,000, 84, r, contract 1 BTC, step 0.00001, min 0.00001, max 100)`.
  Risk-based sizing means notional above the ₹1 lakh investment, i.e. a leveraged venue
  (perpetual/CFD), the same basis as gold CFDs. Funding/swap is not modelled.
- Cost per unit = 0.0022 × E (0.10% fee + 0.01% slippage, each side), via `research.costs.CostModel(22 bps)`.
- Admission: `net_profit_at_target_inr(2r, cost, 1, lots, 84, 0.312) ≥ ₹30,000`.
- INR per trade = `usd_quote_pnl_inr(R·r − cost, 1, lots, 84)`, minus 31.2% if positive (USDT = USD).

## Controls (same signals, same r)
- `random`: same C2 close bar, random side, 200 seeds. `long_only`: same entry, always long.

## Decision (per arm, no arm picking)
- Design gate: mean net R > 0 AND > random 95th percentile → that arm may use the holdout.
- Holdout PASS iff admitted n ≥ 30 AND INR net > 0 AND mean net R > random 95th pct AND > long_only.
  n < 30 → INSUFFICIENT; otherwise FAIL. A pass is evidence for that arm only.
