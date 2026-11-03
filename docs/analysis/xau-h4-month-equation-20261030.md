# XAUUSD H4 frozen-equation month study

UTC window: 2026-08-16 22:00:00 to 2026-09-16 15:45:00 (exclusive).
Input: 2085 M15 rows; 139 feature-eligible closed H4 bars.

Funnel: {'accumulation': 55, 'accumulation_fvg': 55, 'equation_candidates': 7, 'full_horizon_candidates': 7}
Overlapping candidates: {'trades': 7, 'outcomes': {'STOPPED': 7}, 'gross_r': -7.0, 'positive': 0}
One trade at a time: {'trades': 6, 'outcomes': {'STOPPED': 6}, 'gross_r': -6.0, 'positive': 0}

CPU/kernel parity: {'n_compared': 7, 'n_closed': 7, 'n_open': 0, 'n_feed_end': 0, 'max_abs_rr': 0.0, 'max_abs_exit': 0.0, 'max_abs_mfe': 0.0, 'max_abs_mae': 0.0, 'max_abs_risk': 0.0, 'max_abs_ledger_sl': 0.0, 'max_abs_step_sl': 0.0, 'n_categorical_mismatches': 0, 'mismatches': [], 'exit_abs_tol': 1e-09, 'rr_abs_tol': 1e-09, 'economic_claims_allowed': False}

## Selected trades

| Entry bar UTC | Entry known at UTC | Entry | SL | TP2 | Outcome | Gross R | H4 bars |
|---|---|---:|---:|---:|---|---:|---:|
| 2026-08-18T04:00:00+00:00 | 2026-08-18T08:00:00+00:00 | 4395.75 | 4380.51 | 4426.24 | STOPPED | -1.00 | 2 |
| 2026-08-20T00:00:00+00:00 | 2026-08-20T04:00:00+00:00 | 4498.84 | 4476.96 | 4542.60 | STOPPED | -1.00 | 2 |
| 2026-08-25T08:00:00+00:00 | 2026-08-25T12:00:00+00:00 | 4642.49 | 4612.58 | 4702.30 | STOPPED | -1.00 | 1 |
| 2026-08-26T00:00:00+00:00 | 2026-08-26T04:00:00+00:00 | 4642.75 | 4622.07 | 4684.10 | STOPPED | -1.00 | 2 |
| 2026-09-07T00:00:00+00:00 | 2026-09-07T04:00:00+00:00 | 4404.13 | 4382.42 | 4447.54 | STOPPED | -1.00 | 2 |
| 2026-09-07T20:00:00+00:00 | 2026-09-08T00:00:00+00:00 | 4422.98 | 4399.83 | 4469.28 | STOPPED | -1.00 | 2 |

## Accounts
- A: starting INR 1,000,000.00; gross full-risk illustration INR -180,000.00; journal statuses {'BOOKED': 6}; booked net excluding unmeasured carry INR -174,156.98.
- B: starting INR 100,000.00; gross full-risk illustration INR -18,000.00; journal statuses {'BOOKED': 2, 'REJECTED': 4}; booked net excluding unmeasured carry INR -5,161.46.

## Measurement boundaries
- Frozen BTC predicate and BTC AMD helper unchanged; M15 AMD sampled at H4 close, UTC H4 grids and UTC feature calendar.
- Feature periods from saved BTC profile; current implementation. No threshold tuning.
- Bar-local stop with 0.2 absolute ATR buffer; TP2 at 2R; TP1 ignored; stop-first; 40 H4 bars; horizon-end close.
- Warm-up and outcome tail from exact-matching reviewed longer feed; entries only inside requested month.
- Measured gold account booking is supplementary and outside the original gross study; unknown overnight carry prevents complete net certification.
- No structural kill, full CRT entry gate, GPU CUDA execution or profitable-strategy claim.
- Missing saved-profile admission keys explicitly sourced from current config: {'drop_budget_rows': 300, 'drop_budget_fraction': 0.02}.
- Prefix check: removing all forward-tail H4 bars leaves every evaluated FVG/wick input identical.
- Account projection uses the same six gross-selected entries; it does not reselect skipped overlap entries after an account admission rejection.
- Market-calendar daily risk stops, full fusion gates and actual broker execution are not applied by this separate research booking projection.
