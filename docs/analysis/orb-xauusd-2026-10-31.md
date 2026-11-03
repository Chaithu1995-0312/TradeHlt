# Opening-range breakout on XAUUSD — 2026-10-31

Point-in-time study. User picked the family ("Opening-range breakout") after the CRT event-link and
structural-FM narrowing were null. Rule, money and gates were written in
`userinvestigation/orb/PREREG.md` before any ORB number was computed.

- Code: `userinvestigation/orb/orb.py` (rule), `run_orb.py` (runner, holdout lock), `test_orb.py` (4 pass).
- Output: `userinvestigation/orb/results/design.json`, `design_trades.csv`.
- No backtest run, no logs written (direct `multi_tp_walk`).

## Rule (summary of PREREG.md)
London-local 08:00–08:59 opening range (4 M15 bars, DST-aware). First M15 close beyond it between
09:00 and 15:45 London → entry at that close; stop at the far side of the range; TP2 at 2R, TP2 final,
SL-first, 8 h time limit. Account B money from the active config: ₹3,000 stop budget →
`size_trade_lots`, `evaluate_net_target` (₹3,000 min net after cost + 31.2% tax), measured F-082 cost.

## Design period — `data/mt5/XAUUSD_M15.csv`, 2024-05-22 → 2026-04-19 (sha 4d73f5ce…)

| Measure | Value |
|---|---|
| Days with a breakout | 489 |
| Admitted (account B) | 373 (29 below min lot, 87 below ₹3,000 net at TP2) |
| TP2 hit / stopped / timed out | 95 / 207 / 71 |
| TP2 win rate | 25.5% (after-tax break-even at 2R: 42.1%) |
| Mean R gross / cost / net | +0.024 / 0.036 / **−0.012** |
| Longs / shorts mean net R | −0.021 (n 231) / +0.004 (n 142) |
| Account B INR net | **−₹1,91,538** total, −₹514 per trade |
| Control: random bar + side, 500 seeds | median −0.028R, 95th pct +0.085R |
| Control: same bar, always long | +0.009R |

**Gate to holdout: NOT met** (mean net R ≤ 0 and below the random control's 95th percentile).
Per the pre-registration the holdout (`XAUUSD_M15_2026-04-20_to_2026-10-06.csv`) is NOT spent,
and `run_orb.py --period holdout` refuses to run.

Reading: the London-open breakout on gold behaves like a random entry with the same stop. Gross
edge +0.02R is smaller than the cost (0.04R). In rupees the zero-edge book loses ~₹514 a trade
because 31.2% tax is taken from winners while losers pay in full. No tuning was done and none
should be: changing the window, target or stop after seeing this would be fitting.
