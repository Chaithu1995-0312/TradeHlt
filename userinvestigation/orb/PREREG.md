# Opening-range breakout (ORB) on XAUUSD M15 — pre-registration

Written 2026-10-31 BEFORE any ORB outcome was computed. User chose the family ("Opening-range
breakout"). One rule, no tuning. If the design period is not positive, the holdout is NOT spent.

## Data (both clocks human-reviewed; corpus SSOT normalizes to UTC)
- Design: `data/mt5/XAUUSD_M15.csv`, 2024-05-22 → 2026-04-19.
- Holdout: `data/mt5/XAUUSD_M15_2026-04-20_to_2026-10-06.csv`, 2026-04-20 → 2026-10-06, used ONCE.
  Note: other rule families (H1/H4 preregs, 2026-10-09) used 22 May–6 Oct 2026 as their holdout;
  this is a new family, so the reuse is a cross-family multiple-testing caveat, recorded here.

## Rule (London open)
1. Opening range = the four M15 bars opening 08:00, 08:15, 08:30, 08:45 **Europe/London local time**
   (DST-aware). All four must exist, else no trade that day. H = max high, L = min low.
2. Breakout window = bars opening 09:00 → 15:45 London time. The FIRST bar whose close > H is a
   LONG; whose close < L is a SHORT. At most one trade per day.
3. Entry E = that bar's close. Stop: LONG SL = L, SHORT SL = H. r = |E − SL| (skip if r ≤ 0).
4. Target TP2 = E + d·2r (TP2 final, no partial — account rule).
5. Walk: `multi_tp_walk(partial_fraction=0, trail_fraction=None)`, SL-first on same-bar ties,
   from the next bar, `max_forward = 32` (8 h), timeout = mark to close.

## Money (account B, from the active config's `capital_management`)
- Cost: `research.costs.xau_measured_cost_model().cost_price(exit_kind, direction)` (F-082).
- Lots: `core.position_sizing.size_trade_lots(₹3,000 SL budget, 84, r, 100, 0.01, 0.01, 10)`;
  `None` → trade rejected (`size_below_min_lot`).
- Admission: `core.position_sizing.evaluate_net_target` (₹3,000 min net after cost + 31.2% tax at TP2).
- INR per trade = `usd_quote_pnl_inr(R_gross·r − cost_price, 100, lots, 84)`, minus 31.2% if positive.

## Controls (same days, same r)
- `random`: a random bar in the breakout window and a random direction, 500 seeds.
- `long_only`: the ORB entry bar, always LONG (gold-drift control).

## Decision
- Design: report n, win rate, mean R gross/net, INR net, controls. Proceed to holdout only if
  design mean net R > 0 AND it beats the random control's 95th percentile.
- Holdout PASS iff admitted n ≥ 30 AND total INR net > 0 AND mean net R > random-control 95th
  percentile AND > long_only. n < 30 → INSUFFICIENT. Otherwise FAIL. No re-run with changes.
