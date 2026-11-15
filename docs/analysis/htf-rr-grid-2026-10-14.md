# Frozen H4/H8 XAUUSD RR comparison — 14 October 2026

All 666 original labels and all 90 original 1.5R portfolio books passed parity. The declared 1.5R/3R/5R grid completed with 1,998 paired records and 270 sequential books. The trace audit passed. This is exposed historical research, not forward validation or a selected trading strategy.

## Period and unchanged rules

Corpus: data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv, 2,300 M15 Bid-proxy bars. Scoring: July 16 00:00 through August 8 00:00 exclusive on the reviewed MT5 broker clock; last bar August 7 23:45. The existing clock/data admission and original freeze hashes passed before outcome replay.

H4/H8 decisions retain the frozen five arms and selected feature cuts. Entry is the first available M15 OPEN after the closed parent is actually available. LONG uses modeled Ask plus entry slip; SHORT uses modeled Bid minus entry slip. Stops remain signal-candle low/high plus the original 0.2 parent ATR buffer and the appropriate Bid/Ask side. No entry/SL/feature refit, session filter, stop widening, forced alternation, partials, trail, terminal liquidation or period extension.

## Account and cost basis

| Account | Capital INR | Allocation INR | Ordinary risk budget INR |
|---|---:|---:|---:|
| baseline | 100,000 | - | 1% current equity, compounding |
| A | 1,000,000 | 100,000 | 30,000 fixed |
| B | 100,000 | 10,000 | 3,000 fixed |

A's 30% allocation risk is a comparison assumption. Allocation is not a margin/leverage/notional enforcement rule. All accounts use contract size 100 oz/lot, FX 84 INR/USD, lot step/minimum 0.01 and maximum 10. Canonical sizing floors legal lots and rejects below minimum.

| Cost case | Spread USD/oz | Entry slip | Stop/market-exit slip | Round-trip commission |
|---|---:|---:|---:|---:|
| BASE | 0.09 | 0.09 | 0.09 | 0.08 |
| SPREAD_011 | 0.11 | 0.09 | 0.09 | 0.08 |
| JOINT_TAIL_PROXY | 0.40 | 0.32 | 0.32 | 0.08 |

Historical actual execution costs are unknown. These saved proxies are unchanged; JOINT_TAIL_PROXY is a diagnostic stress case, not a measured joint quantile. Funding is signed: LONG -0.5759 and SHORT +0.39793 USD/oz per weighted night, broker-midnight Wednesday triple. The credit-removal sensitivity retains all debits and removes positive credits on the same recorded trades; it does not rerun baseline compounding sizes.

For d=+1 LONG or -1 SHORT, R=d(E-SL)>0; ordinary loss D=R+stop_slip+round_trip_commission; Q(m)=mD+market_exit_slip+round_trip_commission; TP=E+dQ(m). Net INR=[d(exit_fill-E)-round_trip_commission+signed_carry]*lots*100*84. Spread/entry slip are embedded in entry/trigger geometry; exit slip is in the exit fill. Each cost is charged once. Reserve=0: m is ordinary net RR before unreserved carry or gap excess, not a guaranteed realized outcome.

## Population and censoring

| Net RR | Settled candidate outcomes | Unresolved candidates | Books with an open position | Zero-settled-fill books |
|---|---:|---:|---:|---:|
| 1.5 | 651 | 15 | 21 | 22 |
| 3 | 636 | 30 | 33 | 22 |
| 5 | 618 | 48 | 45 | 22 |

There are 93 unresolved paired outcomes and 99 books with open positions across the complete grid. Paired records overlap and are not portfolio returns or independent trades. Books report settled cash only; no end mark or unrealized funding valuation was invented. Full-population RR ranking is prohibited. Common-settled comparisons in summary.json are descriptive subset diagnostics.

## H8 selected-feature accounts A and B, BASE costs

This table continues the previously discussed H8 sequence; it is not a choice of the best arm. The unchanged selected rules are LONG lower_wick_ratio>=0.2 and SHORT body_ratio<=0.33.

| RR | Account | Settled / wins | LONG net INR | SHORT net INR | Combined settled INR | Open position |
|---|---|---:|---:|---:|---:|---|
| 1.5 | A | 8 / 4 | 56,757.64 | 2,108.16 | 58,865.80 | No |
| 1.5 | B | 4 / 2 | -330.15 | 4,101.64 | 3,771.49 | No |
| 3 | A | 6 / 1 | 20,146.64 | -86,861.89 | -66,715.24 | No |
| 3 | B | 3 / 0 | -6,117.65 | -2,645.29 | -8,762.94 | No |
| 5 | A | 5 / 0 | -62,603.87 | -86,861.89 | -149,465.76 | Yes |
| 5 | B | 3 / 0 | -6,117.65 | -2,645.29 | -8,762.94 | No |

The larger target did not multiply the original income. At 3R these two books ended with negative settled cash. At 5R Account A had five settled losses and one still-open LONG; Account B had the same three settled losses as its 3R book. Different holding periods change which later signals can enter, so trade sequences must be recalculated.

Account A's unresolved 5R LONG entered 2026-07-30T01:00:00 at 4069.20000, SL 3985.35657, TP 4489.43714, 0.04 lots. Its final P&L is unknown; it was retained open at EOF.

## H8 selected-feature cost sensitivity

| RR | Cost | Account | Settled cash INR | No positive carry INR | Open |
|---|---|---|---:|---:|---|
| 1.5 | BASE | A | 58,865.80 | 57,528.76 | No |
| 1.5 | BASE | B | 3,771.49 | 3,738.07 | No |
| 1.5 | SPREAD_011 | A | 58,905.28 | 57,568.24 | No |
| 1.5 | SPREAD_011 | B | 3,774.01 | 3,740.59 | No |
| 1.5 | JOINT_TAIL_PROXY | A | 57,620.20 | 56,350.01 | No |
| 1.5 | JOINT_TAIL_PROXY | B | 1,542.07 | 1,508.64 | No |
| 3 | BASE | A | -66,715.24 | -67,985.44 | No |
| 3 | BASE | B | -8,762.94 | -8,829.79 | No |
| 3 | SPREAD_011 | A | -65,380.23 | -66,650.42 | No |
| 3 | SPREAD_011 | B | -8,771.34 | -8,838.19 | No |
| 3 | JOINT_TAIL_PROXY | A | -60,679.65 | -61,849.56 | No |
| 3 | JOINT_TAIL_PROXY | B | -7,390.25 | -7,457.10 | No |
| 5 | BASE | A | -149,465.76 | -150,735.95 | Yes |
| 5 | BASE | B | -8,762.94 | -8,829.79 | No |
| 5 | SPREAD_011 | A | -148,150.90 | -149,421.10 | Yes |
| 5 | SPREAD_011 | B | -8,771.34 | -8,838.19 | No |
| 5 | JOINT_TAIL_PROXY | A | -144,206.32 | -145,376.23 | Yes |
| 5 | JOINT_TAIL_PROXY | B | -7,390.25 | -7,457.10 | No |

Cost stress need not monotonically reduce a fixed-net-RR book: changed price geometry can alter fills, lot floors, target reach and occupancy. This comparison cannot establish whether the historical slippage assumptions were too harsh; historical quotes/fills are unavailable.

## All-frame candidate outcomes, BASE

These include the full frozen LONG/SHORT controls, not only the selected-feature trade lists. Mean R excludes censored candidates and cannot rank whole populations.

| RR | Frame | Side | Wins / settled | Unresolved | Mean settled net ordinary R |
|---|---|---|---:|---:|---:|
| 1.5 | H4 | LONG | 33 / 79 | 2 | 0.0355 |
| 1.5 | H4 | SHORT | 26 / 80 | 1 | -0.1917 |
| 1.5 | H8 | LONG | 15 / 29 | 1 | 0.2838 |
| 1.5 | H8 | SHORT | 4 / 29 | 1 | -0.6460 |
| 3 | H4 | LONG | 24 / 76 | 5 | 0.2449 |
| 3 | H4 | SHORT | 13 / 79 | 2 | -0.3408 |
| 3 | H8 | LONG | 12 / 28 | 2 | 0.6931 |
| 3 | H8 | SHORT | 2 / 29 | 1 | -0.7105 |
| 5 | H4 | LONG | 16 / 73 | 8 | 0.2841 |
| 5 | H4 | SHORT | 7 / 79 | 2 | -0.4592 |
| 5 | H8 | LONG | 9 / 25 | 5 | 1.1305 |
| 5 | H8 | SHORT | 0 / 29 | 1 | -0.9835 |

## Trace and risk audit

All 1,905 settled candidate ledgers and 2,080 settled portfolio-trade instances passed quote-side fill, cost/carry-once, target/risk normalization, timing, legal sizing, cash/capital and occupancy checks. Native/reference kernels checked 156,008 later-bar steps during execution.

Event ownership: 99 entry-bar outcomes, 19 opening-quote outcomes and 1,787 later-bar outcomes. Native gross R is absent for entry/open events; raw R and ordinary net R remain distinct.

There were 95 actual-loss budget-overrun instances across replicated books: 78 with negative funding and 17 with adverse stop gaps. These are repeated portfolio instances, not independent market events. Largest recorded excess: INR 27,041.07 above its ordinary budget. All planned lot exposures stayed within their budgets; the zero-reserve plan does not cap actual gap/funding loss.

The metrics audit reuses analytics.metrics_oracle for ordinary-net-R profit factor, win rate, mean R and capital drawdown. PF 999 is the existing no-loss sentinel; empty ledgers use 0. No annualized inference is reported. Occupancy skips, rejected eligible candidates and signals blocked after an unresolved position are recorded for every book.

## Provenance and interpretation

Adapter source: ca1aeec9215ae51254f60dfee036916439c3757d. Corrected driver commit: 95e42f8; matching attestation commit: 1ed3813. The first replay attempt failed because the accounts list was treated as a mapping. Its traceback is retained in validation.json. The mapping correction restored the original producer's ID-keyed account shape without changing values.

The initial five-dependency admission rejection is also retained. Original RR/source-input freezes and original SBR strategy/forward period are unchanged. The frozen designs retain their creation-time status; this report and current validation evidence record execution.

This period was already exposed and 56 feature cuts were searched. No best RR, profitable edge, production activation or forward-validation claim follows. The next hypothesis/untouched validation period must be separately declared; no additional targets, features or dates were searched here.

## Evidence

[Original parity](evidence/htf-rr-grid-2026-10-14/parity.json), [paired outcomes](evidence/htf-rr-grid-2026-10-14/paired.json), [all portfolio traces](evidence/htf-rr-grid-2026-10-14/portfolios.json), [summary](evidence/htf-rr-grid-2026-10-14/summary.json), [metrics and trace audit](evidence/htf-rr-grid-2026-10-14/metrics-audit.json), [validation/attempts](evidence/htf-rr-grid-2026-10-14/validation.json), [driver](evidence/htf-rr-grid-2026-10-14/method.txt), [audit method](evidence/htf-rr-grid-2026-10-14/audit.txt).

## Complete 270-book table

Net values below contain settled trades only. PF is ordinary-net-R based; 'no loss' denotes the 999 sentinel. Hold is mean settled M15 bar count, not wall-clock time; closed-cash drawdown excludes open-position MTM. A zero-fill book is not an economic test.

| RR | Frame | Cost | Account | Arm | Settled / wins | PF | Net INR | No credits INR | Closed DD % | Hold bars | Open | Risk overruns |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| 1.5 | H4 | BASE | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H4 | BASE | A | BREAKOUT_BOTH | 12 / 6 | 1.475 | 84,332.82 | 82,594.66 | 11.25 | 92.17 | Yes | 1 |
| 1.5 | H4 | BASE | B | BREAKOUT_BOTH | 7 / 4 | 2.032 | 7,413.38 | 7,179.39 | 4.25 | 80.00 | No | 0 |
| 1.5 | H4 | BASE | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H4 | BASE | A | SWEEP_RECLAIM_BOTH | 10 / 3 | 0.625 | -76,896.48 | -77,899.26 | 7.69 | 89.40 | No | 2 |
| 1.5 | H4 | BASE | B | SWEEP_RECLAIM_BOTH | 10 / 4 | 0.967 | -1,814.22 | -1,814.22 | 7.98 | 40.60 | No | 0 |
| 1.5 | H4 | BASE | baseline | ALL_LONG_CONTROL | 16 / 3 | 0.346 | -6,584.40 | -6,584.40 | 6.94 | 3.50 | No | 0 |
| 1.5 | H4 | BASE | A | ALL_LONG_CONTROL | 19 / 9 | 1.309 | 82,156.67 | 82,156.67 | 14.08 | 70.47 | Yes | 3 |
| 1.5 | H4 | BASE | B | ALL_LONG_CONTROL | 34 / 13 | 0.915 | -6,114.98 | -6,114.98 | 23.33 | 25.65 | No | 0 |
| 1.5 | H4 | BASE | baseline | ALL_SHORT_CONTROL | 8 / 3 | 0.900 | -600.97 | -600.97 | 2.93 | 8.62 | No | 0 |
| 1.5 | H4 | BASE | A | ALL_SHORT_CONTROL | 23 / 6 | 0.541 | -219,085.52 | -227,676.03 | 29.27 | 54.65 | Yes | 0 |
| 1.5 | H4 | BASE | B | ALL_SHORT_CONTROL | 33 / 9 | 0.551 | -25,405.80 | -26,341.73 | 30.24 | 28.82 | No | 1 |
| 1.5 | H4 | BASE | baseline | SELECTED_FEATURE | 13 / 6 | 1.286 | 1,489.36 | 1,489.36 | 2.57 | 5.92 | No | 0 |
| 1.5 | H4 | BASE | A | SELECTED_FEATURE | 28 / 11 | 0.927 | -40,206.45 | -47,660.47 | 19.83 | 35.21 | Yes | 1 |
| 1.5 | H4 | BASE | B | SELECTED_FEATURE | 31 / 12 | 0.914 | -1,024.37 | -1,726.32 | 18.12 | 24.55 | No | 1 |
| 1.5 | H4 | SPREAD_011 | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H4 | SPREAD_011 | A | BREAKOUT_BOTH | 12 / 6 | 1.475 | 84,374.82 | 82,636.66 | 11.25 | 92.25 | Yes | 1 |
| 1.5 | H4 | SPREAD_011 | B | BREAKOUT_BOTH | 7 / 4 | 2.032 | 7,418.42 | 7,184.43 | 4.25 | 80.14 | No | 0 |
| 1.5 | H4 | SPREAD_011 | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H4 | SPREAD_011 | A | SWEEP_RECLAIM_BOTH | 10 / 3 | 0.625 | -76,935.12 | -77,937.90 | 7.69 | 89.40 | No | 2 |
| 1.5 | H4 | SPREAD_011 | B | SWEEP_RECLAIM_BOTH | 10 / 4 | 0.967 | -1,819.26 | -1,819.26 | 7.99 | 40.60 | No | 0 |
| 1.5 | H4 | SPREAD_011 | baseline | ALL_LONG_CONTROL | 16 / 3 | 0.346 | -6,542.78 | -6,542.78 | 6.90 | 3.50 | No | 0 |
| 1.5 | H4 | SPREAD_011 | A | ALL_LONG_CONTROL | 19 / 9 | 1.309 | 82,154.99 | 82,154.99 | 14.09 | 70.47 | Yes | 3 |
| 1.5 | H4 | SPREAD_011 | B | ALL_LONG_CONTROL | 34 / 13 | 0.915 | -6,122.92 | -6,122.92 | 23.35 | 25.68 | No | 0 |
| 1.5 | H4 | SPREAD_011 | baseline | ALL_SHORT_CONTROL | 8 / 3 | 0.900 | -601.81 | -601.81 | 2.93 | 8.62 | No | 0 |
| 1.5 | H4 | SPREAD_011 | A | ALL_SHORT_CONTROL | 23 / 6 | 0.541 | -219,356.84 | -227,947.35 | 29.30 | 54.65 | Yes | 0 |
| 1.5 | H4 | SPREAD_011 | B | ALL_SHORT_CONTROL | 33 / 9 | 0.551 | -25,440.24 | -26,376.17 | 30.28 | 28.82 | No | 1 |
| 1.5 | H4 | SPREAD_011 | baseline | SELECTED_FEATURE | 13 / 6 | 1.286 | 1,472.56 | 1,472.56 | 2.60 | 5.92 | No | 0 |
| 1.5 | H4 | SPREAD_011 | A | SELECTED_FEATURE | 28 / 11 | 0.927 | -40,236.79 | -47,690.81 | 19.85 | 35.21 | Yes | 1 |
| 1.5 | H4 | SPREAD_011 | B | SELECTED_FEATURE | 31 / 12 | 0.914 | -1,003.76 | -1,705.70 | 18.13 | 24.55 | No | 1 |
| 1.5 | H4 | JOINT_TAIL_PROXY | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | A | BREAKOUT_BOTH | 12 / 6 | 1.475 | 79,825.91 | 78,288.31 | 11.38 | 92.25 | Yes | 1 |
| 1.5 | H4 | JOINT_TAIL_PROXY | B | BREAKOUT_BOTH | 7 / 4 | 2.031 | 7,607.42 | 7,373.43 | 4.36 | 80.71 | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | A | SWEEP_RECLAIM_BOTH | 10 / 3 | 0.625 | -68,926.22 | -69,761.88 | 6.89 | 89.60 | No | 1 |
| 1.5 | H4 | JOINT_TAIL_PROXY | B | SWEEP_RECLAIM_BOTH | 10 / 4 | 0.968 | -473.16 | -473.16 | 6.83 | 40.80 | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | baseline | ALL_LONG_CONTROL | 14 / 2 | 0.250 | -6,866.53 | -6,866.53 | 7.25 | 4.14 | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | A | ALL_LONG_CONTROL | 19 / 9 | 1.310 | 83,996.70 | 83,996.70 | 13.95 | 70.47 | Yes | 4 |
| 1.5 | H4 | JOINT_TAIL_PROXY | B | ALL_LONG_CONTROL | 33 / 12 | 0.844 | -5,977.63 | -5,977.63 | 25.49 | 26.55 | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | baseline | ALL_SHORT_CONTROL | 6 / 2 | 0.750 | -431.44 | -431.44 | 2.95 | 10.17 | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | A | ALL_SHORT_CONTROL | 23 / 6 | 0.541 | -220,265.45 | -228,688.84 | 29.37 | 54.70 | Yes | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | B | ALL_SHORT_CONTROL | 33 / 9 | 0.551 | -25,074.82 | -25,977.32 | 30.08 | 28.97 | No | 1 |
| 1.5 | H4 | JOINT_TAIL_PROXY | baseline | SELECTED_FEATURE | 10 / 4 | 1.000 | 346.39 | 346.39 | 1.70 | 6.20 | No | 0 |
| 1.5 | H4 | JOINT_TAIL_PROXY | A | SELECTED_FEATURE | 27 / 9 | 0.719 | -149,093.73 | -156,246.92 | 26.61 | 36.74 | Yes | 1 |
| 1.5 | H4 | JOINT_TAIL_PROXY | B | SELECTED_FEATURE | 30 / 10 | 0.727 | -13,233.13 | -13,935.08 | 19.11 | 25.63 | No | 1 |
| 1.5 | H8 | BASE | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | BASE | A | BREAKOUT_BOTH | 5 / 3 | 2.252 | 68,362.04 | 67,760.37 | 5.45 | 159.20 | No | 0 |
| 1.5 | H8 | BASE | B | BREAKOUT_BOTH | 2 / 1 | 1.500 | 395.05 | 395.05 | 2.66 | 43.00 | No | 0 |
| 1.5 | H8 | BASE | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | BASE | A | SWEEP_RECLAIM_BOTH | 2 / 2 | no loss | 85,327.49 | 85,327.49 | 0.00 | 245.00 | No | 0 |
| 1.5 | H8 | BASE | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | BASE | baseline | ALL_LONG_CONTROL | 1 / 0 | 0.000 | -942.35 | -942.35 | 0.94 | 3.00 | No | 0 |
| 1.5 | H8 | BASE | A | ALL_LONG_CONTROL | 14 / 7 | 1.474 | 90,833.68 | 90,833.68 | 12.96 | 72.57 | Yes | 1 |
| 1.5 | H8 | BASE | B | ALL_LONG_CONTROL | 16 / 6 | 0.893 | -1,080.92 | -1,080.92 | 16.18 | 25.25 | No | 0 |
| 1.5 | H8 | BASE | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | BASE | A | ALL_SHORT_CONTROL | 11 / 2 | 0.339 | -167,197.16 | -170,640.05 | 16.72 | 96.00 | Yes | 0 |
| 1.5 | H8 | BASE | B | ALL_SHORT_CONTROL | 11 / 2 | 0.336 | -15,911.77 | -16,012.04 | 15.91 | 39.00 | Yes | 0 |
| 1.5 | H8 | BASE | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | BASE | A | SELECTED_FEATURE | 8 / 4 | 1.495 | 58,865.80 | 57,528.76 | 5.78 | 108.88 | No | 0 |
| 1.5 | H8 | BASE | B | SELECTED_FEATURE | 4 / 2 | 1.487 | 3,771.49 | 3,738.07 | 2.73 | 45.50 | No | 0 |
| 1.5 | H8 | SPREAD_011 | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | SPREAD_011 | A | BREAKOUT_BOTH | 5 / 3 | 2.252 | 68,388.92 | 67,787.25 | 5.45 | 159.20 | No | 0 |
| 1.5 | H8 | SPREAD_011 | B | BREAKOUT_BOTH | 2 / 1 | 1.500 | 395.89 | 395.89 | 2.66 | 43.00 | No | 0 |
| 1.5 | H8 | SPREAD_011 | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | SPREAD_011 | A | SWEEP_RECLAIM_BOTH | 2 / 2 | no loss | 85,355.21 | 85,355.21 | 0.00 | 245.00 | No | 0 |
| 1.5 | H8 | SPREAD_011 | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | SPREAD_011 | baseline | ALL_LONG_CONTROL | 1 / 0 | 0.000 | -944.03 | -944.03 | 0.94 | 3.00 | No | 0 |
| 1.5 | H8 | SPREAD_011 | A | ALL_LONG_CONTROL | 14 / 7 | 1.474 | 89,741.99 | 89,741.99 | 12.87 | 72.57 | Yes | 1 |
| 1.5 | H8 | SPREAD_011 | B | ALL_LONG_CONTROL | 16 / 6 | 0.893 | -1,091.00 | -1,091.00 | 16.20 | 25.25 | No | 0 |
| 1.5 | H8 | SPREAD_011 | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | SPREAD_011 | A | ALL_SHORT_CONTROL | 11 / 2 | 0.339 | -167,295.44 | -170,738.33 | 16.73 | 97.45 | Yes | 0 |
| 1.5 | H8 | SPREAD_011 | B | ALL_SHORT_CONTROL | 11 / 2 | 0.336 | -15,923.53 | -16,023.80 | 15.92 | 40.45 | Yes | 0 |
| 1.5 | H8 | SPREAD_011 | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | SPREAD_011 | A | SELECTED_FEATURE | 8 / 4 | 1.495 | 58,905.28 | 57,568.24 | 5.78 | 110.88 | No | 0 |
| 1.5 | H8 | SPREAD_011 | B | SELECTED_FEATURE | 4 / 2 | 1.487 | 3,774.01 | 3,740.59 | 2.74 | 49.50 | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | A | BREAKOUT_BOTH | 5 / 3 | 2.252 | 69,396.92 | 68,795.25 | 5.56 | 160.20 | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | B | BREAKOUT_BOTH | 2 / 1 | 1.500 | 427.39 | 427.39 | 2.72 | 45.50 | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | A | SWEEP_RECLAIM_BOTH | 2 / 2 | no loss | 86,394.71 | 86,394.71 | 0.00 | 245.00 | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | baseline | ALL_LONG_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | A | ALL_LONG_CONTROL | 14 / 7 | 1.475 | 93,796.59 | 93,796.59 | 12.72 | 72.93 | Yes | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | B | ALL_LONG_CONTROL | 16 / 6 | 0.895 | -6,108.10 | -6,108.10 | 16.71 | 23.56 | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | A | ALL_SHORT_CONTROL | 11 / 2 | 0.339 | -170,555.42 | -173,931.46 | 17.06 | 97.45 | Yes | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | B | ALL_SHORT_CONTROL | 11 / 2 | 0.335 | -14,390.36 | -14,457.22 | 14.39 | 37.55 | Yes | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | A | SELECTED_FEATURE | 8 / 4 | 1.495 | 57,620.20 | 56,350.01 | 5.50 | 110.88 | No | 0 |
| 1.5 | H8 | JOINT_TAIL_PROXY | B | SELECTED_FEATURE | 4 / 2 | 1.488 | 1,542.07 | 1,508.64 | 2.92 | 49.50 | No | 0 |
| 3 | H4 | BASE | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H4 | BASE | A | BREAKOUT_BOTH | 5 / 2 | 2.080 | 94,619.59 | 89,605.67 | 5.13 | 238.80 | Yes | 0 |
| 3 | H4 | BASE | B | BREAKOUT_BOTH | 6 / 2 | 1.495 | 4,832.08 | 4,631.53 | 8.67 | 108.00 | No | 0 |
| 3 | H4 | BASE | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H4 | BASE | A | SWEEP_RECLAIM_BOTH | 7 / 1 | 0.467 | -94,947.60 | -95,950.38 | 14.95 | 169.14 | No | 3 |
| 3 | H4 | BASE | B | SWEEP_RECLAIM_BOTH | 8 / 2 | 0.950 | -3,424.10 | -3,424.10 | 13.33 | 91.62 | No | 1 |
| 3 | H4 | BASE | baseline | ALL_LONG_CONTROL | 16 / 2 | 0.429 | -6,008.69 | -6,008.69 | 7.47 | 6.31 | No | 0 |
| 3 | H4 | BASE | A | ALL_LONG_CONTROL | 6 / 3 | 2.891 | 155,143.49 | 155,143.49 | 8.88 | 242.33 | Yes | 0 |
| 3 | H4 | BASE | B | ALL_LONG_CONTROL | 25 / 7 | 1.142 | 8,377.09 | 8,377.09 | 18.12 | 43.80 | Yes | 0 |
| 3 | H4 | BASE | baseline | ALL_SHORT_CONTROL | 8 / 2 | 1.000 | 40.07 | 40.07 | 4.57 | 9.88 | No | 0 |
| 3 | H4 | BASE | A | ALL_SHORT_CONTROL | 14 / 2 | 0.515 | -159,853.90 | -168,009.88 | 21.22 | 96.14 | Yes | 0 |
| 3 | H4 | BASE | B | ALL_SHORT_CONTROL | 20 / 4 | 0.768 | -4,545.87 | -5,348.10 | 11.59 | 57.90 | Yes | 0 |
| 3 | H4 | BASE | baseline | SELECTED_FEATURE | 11 / 4 | 1.714 | 4,072.60 | 4,072.60 | 2.51 | 7.91 | Yes | 0 |
| 3 | H4 | BASE | A | SELECTED_FEATURE | 16 / 3 | 0.657 | -137,142.61 | -145,465.71 | 22.80 | 62.19 | Yes | 1 |
| 3 | H4 | BASE | B | SELECTED_FEATURE | 18 / 4 | 0.817 | -4,388.72 | -5,057.24 | 12.49 | 52.50 | Yes | 1 |
| 3 | H4 | SPREAD_011 | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H4 | SPREAD_011 | A | BREAKOUT_BOTH | 5 / 2 | 2.080 | 94,713.67 | 89,699.75 | 5.14 | 238.80 | Yes | 0 |
| 3 | H4 | SPREAD_011 | B | BREAKOUT_BOTH | 6 / 2 | 1.495 | 4,835.44 | 4,634.89 | 8.67 | 108.00 | No | 0 |
| 3 | H4 | SPREAD_011 | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H4 | SPREAD_011 | A | SWEEP_RECLAIM_BOTH | 7 / 1 | 0.467 | -95,003.04 | -96,005.82 | 14.96 | 169.14 | No | 3 |
| 3 | H4 | SPREAD_011 | B | SWEEP_RECLAIM_BOTH | 8 / 2 | 0.950 | -3,427.46 | -3,427.46 | 13.34 | 91.62 | No | 1 |
| 3 | H4 | SPREAD_011 | baseline | ALL_LONG_CONTROL | 16 / 2 | 0.429 | -6,042.29 | -6,042.29 | 7.51 | 6.31 | No | 0 |
| 3 | H4 | SPREAD_011 | A | ALL_LONG_CONTROL | 6 / 3 | 2.891 | 155,279.57 | 155,279.57 | 8.90 | 242.33 | Yes | 0 |
| 3 | H4 | SPREAD_011 | B | ALL_LONG_CONTROL | 25 / 7 | 1.142 | 8,373.73 | 8,373.73 | 18.15 | 43.80 | Yes | 0 |
| 3 | H4 | SPREAD_011 | baseline | ALL_SHORT_CONTROL | 8 / 2 | 1.000 | 40.07 | 40.07 | 4.58 | 9.88 | No | 0 |
| 3 | H4 | SPREAD_011 | A | ALL_SHORT_CONTROL | 14 / 2 | 0.515 | -160,013.50 | -168,169.48 | 21.24 | 96.14 | Yes | 0 |
| 3 | H4 | SPREAD_011 | B | ALL_SHORT_CONTROL | 20 / 4 | 0.768 | -4,544.19 | -5,346.42 | 11.60 | 57.90 | Yes | 0 |
| 3 | H4 | SPREAD_011 | baseline | SELECTED_FEATURE | 11 / 4 | 1.714 | 4,060.84 | 4,060.84 | 2.54 | 7.91 | Yes | 0 |
| 3 | H4 | SPREAD_011 | A | SELECTED_FEATURE | 16 / 3 | 0.657 | -137,343.46 | -145,666.57 | 22.82 | 62.19 | Yes | 1 |
| 3 | H4 | SPREAD_011 | B | SELECTED_FEATURE | 18 / 4 | 0.817 | -4,378.19 | -5,046.71 | 12.50 | 52.50 | Yes | 1 |
| 3 | H4 | JOINT_TAIL_PROXY | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | A | BREAKOUT_BOTH | 5 / 2 | 2.079 | 91,941.72 | 87,596.32 | 4.92 | 238.80 | Yes | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | B | BREAKOUT_BOTH | 6 / 2 | 1.495 | 4,961.44 | 4,760.89 | 8.89 | 108.00 | No | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | A | SWEEP_RECLAIM_BOTH | 7 / 1 | 0.468 | -87,624.15 | -88,459.80 | 14.34 | 170.00 | No | 2 |
| 3 | H4 | JOINT_TAIL_PROXY | B | SWEEP_RECLAIM_BOTH | 8 / 2 | 0.952 | -3,553.46 | -3,553.46 | 13.75 | 92.50 | No | 1 |
| 3 | H4 | JOINT_TAIL_PROXY | baseline | ALL_LONG_CONTROL | 15 / 2 | 0.462 | -5,137.26 | -5,137.26 | 6.73 | 4.80 | No | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | A | ALL_LONG_CONTROL | 6 / 3 | 2.892 | 156,785.81 | 156,785.81 | 8.91 | 242.33 | Yes | 1 |
| 3 | H4 | JOINT_TAIL_PROXY | B | ALL_LONG_CONTROL | 25 / 7 | 1.143 | 11,584.53 | 11,584.53 | 17.11 | 44.24 | Yes | 1 |
| 3 | H4 | JOINT_TAIL_PROXY | baseline | ALL_SHORT_CONTROL | 6 / 2 | 1.500 | 2,124.71 | 2,124.71 | 2.91 | 11.50 | No | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | A | ALL_SHORT_CONTROL | 14 / 2 | 0.515 | -155,576.28 | -163,698.83 | 21.09 | 96.21 | Yes | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | B | ALL_SHORT_CONTROL | 20 / 4 | 0.767 | -8,080.80 | -8,849.60 | 13.42 | 58.00 | Yes | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | baseline | SELECTED_FEATURE | 10 / 4 | 2.000 | 5,501.39 | 5,501.39 | 2.63 | 9.20 | Yes | 0 |
| 3 | H4 | JOINT_TAIL_PROXY | A | SELECTED_FEATURE | 17 / 4 | 0.877 | -41,919.00 | -49,941.27 | 20.77 | 58.41 | Yes | 1 |
| 3 | H4 | JOINT_TAIL_PROXY | B | SELECTED_FEATURE | 19 / 5 | 1.023 | 269.85 | -398.68 | 13.52 | 49.84 | Yes | 1 |
| 3 | H8 | BASE | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | BASE | A | BREAKOUT_BOTH | 4 / 2 | 3.009 | 114,265.96 | 113,196.32 | 5.45 | 241.25 | No | 0 |
| 3 | H8 | BASE | B | BREAKOUT_BOTH | 2 / 1 | 3.016 | 3,482.37 | 3,448.94 | 2.66 | 113.00 | No | 0 |
| 3 | H8 | BASE | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | BASE | A | SWEEP_RECLAIM_BOTH | 2 / 1 | 2.802 | 51,965.50 | 51,965.50 | 3.08 | 404.50 | No | 1 |
| 3 | H8 | BASE | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | BASE | baseline | ALL_LONG_CONTROL | 1 / 0 | 0.000 | -942.35 | -942.35 | 0.94 | 3.00 | No | 0 |
| 3 | H8 | BASE | A | ALL_LONG_CONTROL | 9 / 3 | 1.431 | 74,901.65 | 74,901.65 | 13.34 | 133.44 | Yes | 2 |
| 3 | H8 | BASE | B | ALL_LONG_CONTROL | 14 / 4 | 1.171 | 1,685.76 | 1,685.76 | 18.12 | 41.43 | No | 1 |
| 3 | H8 | BASE | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | BASE | A | ALL_SHORT_CONTROL | 7 / 0 | 0.000 | -191,909.53 | -196,254.92 | 19.19 | 176.43 | Yes | 0 |
| 3 | H8 | BASE | B | ALL_SHORT_CONTROL | 10 / 1 | 0.335 | -16,703.83 | -16,804.10 | 16.70 | 48.40 | Yes | 0 |
| 3 | H8 | BASE | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | BASE | A | SELECTED_FEATURE | 6 / 1 | 0.580 | -66,715.24 | -67,985.44 | 14.95 | 168.17 | No | 1 |
| 3 | H8 | BASE | B | SELECTED_FEATURE | 3 / 0 | 0.000 | -8,762.94 | -8,829.79 | 8.76 | 100.00 | No | 1 |
| 3 | H8 | SPREAD_011 | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | SPREAD_011 | A | BREAKOUT_BOTH | 4 / 2 | 3.009 | 114,328.12 | 113,258.48 | 5.45 | 241.25 | No | 0 |
| 3 | H8 | SPREAD_011 | B | BREAKOUT_BOTH | 2 / 1 | 3.016 | 3,485.73 | 3,452.30 | 2.66 | 113.00 | No | 0 |
| 3 | H8 | SPREAD_011 | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | SPREAD_011 | A | SWEEP_RECLAIM_BOTH | 2 / 1 | 2.803 | 51,973.90 | 51,973.90 | 3.08 | 404.50 | No | 1 |
| 3 | H8 | SPREAD_011 | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | SPREAD_011 | baseline | ALL_LONG_CONTROL | 1 / 0 | 0.000 | -944.03 | -944.03 | 0.94 | 3.00 | No | 0 |
| 3 | H8 | SPREAD_011 | A | ALL_LONG_CONTROL | 9 / 3 | 1.431 | 71,372.82 | 71,372.82 | 13.28 | 133.44 | Yes | 2 |
| 3 | H8 | SPREAD_011 | B | ALL_LONG_CONTROL | 14 / 4 | 1.171 | 1,674.00 | 1,674.00 | 18.14 | 41.43 | No | 1 |
| 3 | H8 | SPREAD_011 | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | SPREAD_011 | A | ALL_SHORT_CONTROL | 7 / 0 | 0.000 | -192,001.93 | -196,347.32 | 19.20 | 176.43 | Yes | 0 |
| 3 | H8 | SPREAD_011 | B | ALL_SHORT_CONTROL | 10 / 1 | 0.335 | -16,715.59 | -16,815.86 | 16.72 | 48.40 | Yes | 0 |
| 3 | H8 | SPREAD_011 | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | SPREAD_011 | A | SELECTED_FEATURE | 6 / 1 | 0.580 | -65,380.23 | -66,650.42 | 14.82 | 168.17 | No | 1 |
| 3 | H8 | SPREAD_011 | B | SELECTED_FEATURE | 3 / 0 | 0.000 | -8,771.34 | -8,838.19 | 8.77 | 100.00 | No | 1 |
| 3 | H8 | JOINT_TAIL_PROXY | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | A | BREAKOUT_BOTH | 4 / 2 | 3.009 | 116,659.12 | 115,589.48 | 5.56 | 241.25 | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | B | BREAKOUT_BOTH | 2 / 1 | 3.016 | 3,611.73 | 3,578.30 | 2.72 | 113.00 | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | A | SWEEP_RECLAIM_BOTH | 2 / 1 | 2.805 | 52,288.90 | 52,288.90 | 3.12 | 404.50 | No | 1 |
| 3 | H8 | JOINT_TAIL_PROXY | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | baseline | ALL_LONG_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | A | ALL_LONG_CONTROL | 9 / 3 | 1.433 | 75,939.96 | 75,939.96 | 12.99 | 133.78 | Yes | 1 |
| 3 | H8 | JOINT_TAIL_PROXY | B | ALL_LONG_CONTROL | 14 / 4 | 1.173 | 1,799.55 | 1,799.55 | 16.47 | 39.21 | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | A | ALL_SHORT_CONTROL | 7 / 0 | 0.000 | -195,466.93 | -199,812.32 | 19.55 | 176.43 | Yes | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | B | ALL_SHORT_CONTROL | 10 / 1 | 0.335 | -15,655.35 | -15,755.63 | 15.66 | 48.60 | Yes | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 3 | H8 | JOINT_TAIL_PROXY | A | SELECTED_FEATURE | 6 / 1 | 0.580 | -60,679.65 | -61,849.56 | 14.42 | 168.17 | No | 1 |
| 3 | H8 | JOINT_TAIL_PROXY | B | SELECTED_FEATURE | 3 / 0 | 0.000 | -7,390.25 | -7,457.10 | 7.39 | 100.00 | No | 0 |
| 5 | H4 | BASE | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H4 | BASE | A | BREAKOUT_BOTH | 8 / 1 | 0.693 | -64,426.33 | -66,164.48 | 17.79 | 138.75 | Yes | 2 |
| 5 | H4 | BASE | B | BREAKOUT_BOTH | 5 / 1 | 1.192 | 3,860.73 | 3,693.60 | 9.47 | 182.80 | No | 0 |
| 5 | H4 | BASE | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H4 | BASE | A | SWEEP_RECLAIM_BOTH | 7 / 1 | 0.794 | -38,161.63 | -39,164.41 | 14.95 | 174.86 | No | 3 |
| 5 | H4 | BASE | B | SWEEP_RECLAIM_BOTH | 7 / 2 | 1.931 | 7,834.58 | 7,834.58 | 10.02 | 89.14 | No | 0 |
| 5 | H4 | BASE | baseline | ALL_LONG_CONTROL | 15 / 2 | 0.769 | -1,666.48 | -1,666.48 | 5.86 | 8.87 | No | 0 |
| 5 | H4 | BASE | A | ALL_LONG_CONTROL | 5 / 2 | 3.228 | 186,284.11 | 186,284.11 | 8.88 | 296.00 | Yes | 0 |
| 5 | H4 | BASE | B | ALL_LONG_CONTROL | 6 / 3 | 4.818 | 29,726.06 | 29,726.06 | 7.71 | 236.83 | Yes | 0 |
| 5 | H4 | BASE | baseline | ALL_SHORT_CONTROL | 8 / 2 | 1.667 | 3,189.54 | 3,189.54 | 4.50 | 10.25 | No | 0 |
| 5 | H4 | BASE | A | ALL_SHORT_CONTROL | 12 / 1 | 0.475 | -162,497.23 | -171,823.12 | 21.18 | 114.33 | Yes | 0 |
| 5 | H4 | BASE | B | ALL_SHORT_CONTROL | 20 / 3 | 0.854 | -2,371.81 | -3,341.17 | 19.33 | 57.95 | Yes | 1 |
| 5 | H4 | BASE | baseline | SELECTED_FEATURE | 10 / 4 | 3.333 | 11,365.66 | 11,365.66 | 2.49 | 12.20 | Yes | 0 |
| 5 | H4 | BASE | A | SELECTED_FEATURE | 5 / 0 | 0.000 | -134,664.96 | -143,756.87 | 13.47 | 237.40 | Yes | 0 |
| 5 | H4 | BASE | B | SELECTED_FEATURE | 8 / 1 | 0.748 | -3,407.00 | -4,108.94 | 13.32 | 153.50 | Yes | 0 |
| 5 | H4 | SPREAD_011 | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H4 | SPREAD_011 | A | BREAKOUT_BOTH | 8 / 1 | 0.693 | -64,475.05 | -66,213.20 | 17.81 | 138.75 | Yes | 2 |
| 5 | H4 | SPREAD_011 | B | BREAKOUT_BOTH | 5 / 1 | 1.192 | 3,862.41 | 3,695.28 | 9.48 | 182.80 | No | 0 |
| 5 | H4 | SPREAD_011 | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H4 | SPREAD_011 | A | SWEEP_RECLAIM_BOTH | 7 / 1 | 0.794 | -38,186.83 | -39,189.61 | 14.96 | 174.86 | No | 3 |
| 5 | H4 | SPREAD_011 | B | SWEEP_RECLAIM_BOTH | 7 / 2 | 1.931 | 7,839.62 | 7,839.62 | 10.02 | 89.14 | No | 0 |
| 5 | H4 | SPREAD_011 | baseline | ALL_LONG_CONTROL | 15 / 2 | 0.769 | -1,691.68 | -1,691.68 | 5.87 | 8.87 | No | 0 |
| 5 | H4 | SPREAD_011 | A | ALL_LONG_CONTROL | 5 / 2 | 3.228 | 186,520.99 | 186,520.99 | 8.90 | 296.00 | Yes | 0 |
| 5 | H4 | SPREAD_011 | B | ALL_LONG_CONTROL | 6 / 3 | 4.818 | 29,757.98 | 29,757.98 | 7.72 | 236.83 | Yes | 0 |
| 5 | H4 | SPREAD_011 | baseline | ALL_SHORT_CONTROL | 8 / 2 | 1.667 | 3,196.26 | 3,196.26 | 4.51 | 10.25 | No | 0 |
| 5 | H4 | SPREAD_011 | A | ALL_SHORT_CONTROL | 12 / 1 | 0.475 | -162,648.43 | -171,974.32 | 21.20 | 114.33 | Yes | 0 |
| 5 | H4 | SPREAD_011 | B | ALL_SHORT_CONTROL | 20 / 3 | 0.854 | -2,365.09 | -3,334.45 | 19.35 | 57.95 | Yes | 1 |
| 5 | H4 | SPREAD_011 | baseline | SELECTED_FEATURE | 10 / 4 | 3.333 | 11,367.34 | 11,367.34 | 2.51 | 12.20 | Yes | 0 |
| 5 | H4 | SPREAD_011 | A | SELECTED_FEATURE | 5 / 0 | 0.000 | -134,744.86 | -143,836.76 | 13.47 | 237.40 | Yes | 0 |
| 5 | H4 | SPREAD_011 | B | SELECTED_FEATURE | 8 / 1 | 0.748 | -3,383.02 | -4,084.97 | 13.32 | 153.50 | Yes | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | A | BREAKOUT_BOTH | 8 / 1 | 0.693 | -57,293.60 | -58,864.63 | 17.32 | 138.88 | Yes | 2 |
| 5 | H4 | JOINT_TAIL_PROXY | B | BREAKOUT_BOTH | 5 / 1 | 1.193 | 3,925.41 | 3,758.28 | 9.73 | 183.00 | No | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | A | SWEEP_RECLAIM_BOTH | 7 / 1 | 0.795 | -29,673.94 | -30,509.59 | 14.34 | 174.86 | No | 2 |
| 5 | H4 | JOINT_TAIL_PROXY | B | SWEEP_RECLAIM_BOTH | 7 / 2 | 1.933 | 8,028.62 | 8,028.62 | 10.36 | 89.14 | No | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | baseline | ALL_LONG_CONTROL | 14 / 2 | 0.821 | -616.77 | -616.77 | 5.07 | 8.79 | No | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | A | ALL_LONG_CONTROL | 5 / 2 | 3.230 | 186,607.46 | 186,607.46 | 8.91 | 296.20 | Yes | 1 |
| 5 | H4 | JOINT_TAIL_PROXY | B | ALL_LONG_CONTROL | 6 / 3 | 4.822 | 32,496.43 | 32,496.43 | 6.55 | 237.50 | Yes | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | baseline | ALL_SHORT_CONTROL | 6 / 2 | 2.500 | 5,532.90 | 5,532.90 | 2.86 | 14.00 | No | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | A | ALL_SHORT_CONTROL | 12 / 1 | 0.474 | -158,641.00 | -167,900.04 | 21.08 | 114.33 | Yes | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | B | ALL_SHORT_CONTROL | 15 / 2 | 0.796 | -2,917.17 | -3,752.82 | 14.07 | 83.00 | Yes | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | baseline | SELECTED_FEATURE | 10 / 4 | 3.308 | 12,258.60 | 12,258.60 | 2.53 | 15.90 | Yes | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | A | SELECTED_FEATURE | 5 / 0 | 0.000 | -137,951.84 | -147,043.74 | 13.80 | 237.40 | Yes | 0 |
| 5 | H4 | JOINT_TAIL_PROXY | B | SELECTED_FEATURE | 8 / 1 | 0.747 | -2,770.01 | -3,471.96 | 13.59 | 155.12 | Yes | 0 |
| 5 | H8 | BASE | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | BASE | A | BREAKOUT_BOTH | 3 / 0 | 0.000 | -82,496.74 | -83,566.38 | 8.25 | 126.67 | Yes | 0 |
| 5 | H8 | BASE | B | BREAKOUT_BOTH | 2 / 0 | 0.000 | -4,661.36 | -4,694.78 | 4.66 | 123.00 | No | 0 |
| 5 | H8 | BASE | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | BASE | A | SWEEP_RECLAIM_BOTH | 1 / 0 | 0.000 | -30,785.01 | -30,785.01 | 3.08 | 204.00 | Yes | 1 |
| 5 | H8 | BASE | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | BASE | baseline | ALL_LONG_CONTROL | 1 / 0 | 0.000 | -942.35 | -942.35 | 0.94 | 3.00 | No | 0 |
| 5 | H8 | BASE | A | ALL_LONG_CONTROL | 7 / 1 | 0.792 | -38,737.05 | -38,737.05 | 13.71 | 90.43 | Yes | 2 |
| 5 | H8 | BASE | B | ALL_LONG_CONTROL | 12 / 2 | 0.973 | -742.58 | -742.58 | 18.34 | 49.83 | Yes | 1 |
| 5 | H8 | BASE | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | BASE | A | ALL_SHORT_CONTROL | 7 / 0 | 0.000 | -191,909.53 | -196,254.92 | 19.19 | 176.43 | Yes | 0 |
| 5 | H8 | BASE | B | ALL_SHORT_CONTROL | 8 / 0 | 0.000 | -19,676.12 | -19,910.10 | 19.68 | 76.75 | Yes | 0 |
| 5 | H8 | BASE | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | BASE | A | SELECTED_FEATURE | 5 / 0 | 0.000 | -149,465.76 | -150,735.95 | 14.95 | 80.80 | Yes | 1 |
| 5 | H8 | BASE | B | SELECTED_FEATURE | 3 / 0 | 0.000 | -8,762.94 | -8,829.79 | 8.76 | 100.00 | No | 1 |
| 5 | H8 | SPREAD_011 | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | SPREAD_011 | A | BREAKOUT_BOTH | 3 / 0 | 0.000 | -82,548.82 | -83,618.46 | 8.25 | 126.67 | Yes | 0 |
| 5 | H8 | SPREAD_011 | B | BREAKOUT_BOTH | 2 / 0 | 0.000 | -4,664.72 | -4,698.14 | 4.66 | 123.00 | No | 0 |
| 5 | H8 | SPREAD_011 | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | SPREAD_011 | A | SWEEP_RECLAIM_BOTH | 1 / 0 | 0.000 | -30,796.77 | -30,796.77 | 3.08 | 204.00 | Yes | 1 |
| 5 | H8 | SPREAD_011 | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | SPREAD_011 | baseline | ALL_LONG_CONTROL | 1 / 0 | 0.000 | -944.03 | -944.03 | 0.94 | 3.00 | No | 0 |
| 5 | H8 | SPREAD_011 | A | ALL_LONG_CONTROL | 7 / 1 | 0.792 | -37,366.76 | -37,366.76 | 13.59 | 90.43 | Yes | 2 |
| 5 | H8 | SPREAD_011 | B | ALL_LONG_CONTROL | 12 / 2 | 0.973 | -757.70 | -757.70 | 18.37 | 49.83 | Yes | 1 |
| 5 | H8 | SPREAD_011 | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | SPREAD_011 | A | ALL_SHORT_CONTROL | 7 / 0 | 0.000 | -192,001.93 | -196,347.32 | 19.20 | 176.43 | Yes | 0 |
| 5 | H8 | SPREAD_011 | B | ALL_SHORT_CONTROL | 8 / 0 | 0.000 | -19,691.24 | -19,925.22 | 19.69 | 76.75 | Yes | 0 |
| 5 | H8 | SPREAD_011 | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | SPREAD_011 | A | SELECTED_FEATURE | 5 / 0 | 0.000 | -148,150.90 | -149,421.10 | 14.82 | 80.80 | Yes | 1 |
| 5 | H8 | SPREAD_011 | B | SELECTED_FEATURE | 3 / 0 | 0.000 | -8,771.34 | -8,838.19 | 8.77 | 100.00 | No | 1 |
| 5 | H8 | JOINT_TAIL_PROXY | baseline | BREAKOUT_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | A | BREAKOUT_BOTH | 3 / 0 | 0.000 | -84,501.82 | -85,571.46 | 8.45 | 126.67 | Yes | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | B | BREAKOUT_BOTH | 2 / 0 | 0.000 | -4,790.72 | -4,824.14 | 4.79 | 123.00 | No | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | baseline | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | A | SWEEP_RECLAIM_BOTH | 1 / 0 | 0.000 | -31,237.77 | -31,237.77 | 3.12 | 204.00 | Yes | 1 |
| 5 | H8 | JOINT_TAIL_PROXY | B | SWEEP_RECLAIM_BOTH | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | baseline | ALL_LONG_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | A | ALL_LONG_CONTROL | 7 / 1 | 0.793 | -38,521.56 | -38,521.56 | 13.35 | 90.57 | Yes | 1 |
| 5 | H8 | JOINT_TAIL_PROXY | B | ALL_LONG_CONTROL | 12 / 2 | 0.976 | -2,214.79 | -2,214.79 | 16.68 | 46.92 | Yes | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | baseline | ALL_SHORT_CONTROL | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | A | ALL_SHORT_CONTROL | 7 / 0 | 0.000 | -195,466.93 | -199,812.32 | 19.55 | 176.43 | Yes | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | B | ALL_SHORT_CONTROL | 8 / 0 | 0.000 | -18,757.00 | -18,990.98 | 18.76 | 76.75 | Yes | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | baseline | SELECTED_FEATURE | 0 / 0 | 0.000 | 0.00 | 0.00 | 0.00 | - | No | 0 |
| 5 | H8 | JOINT_TAIL_PROXY | A | SELECTED_FEATURE | 5 / 0 | 0.000 | -144,206.32 | -145,376.23 | 14.42 | 80.80 | Yes | 1 |
| 5 | H8 | JOINT_TAIL_PROXY | B | SELECTED_FEATURE | 3 / 0 | 0.000 | -7,390.25 | -7,457.10 | 7.39 | 100.00 | No | 0 |
