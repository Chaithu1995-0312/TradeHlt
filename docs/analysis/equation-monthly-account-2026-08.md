# August 2026 — chronological XAUUSD account result

Generated UTC: 2026-10-28T22:27:37.316751+00:00
Result: opening account INR 100,000; closing account INR 100,000; realized profit/loss INR 0; return 0%; accepted account trades 0.

## Verified claim table

| Claim | Result | Evidence |
|---|---|---|
| 1,940 canonical-UTC August bars; 1,862 evaluated bars | CONFIRMED | corpus_store records grouped by UTC month; L3 rows; exact hashes in companion JSON |
| One engine candidate was rejected; zero trades entered the account journal | CONFIRMED | TRADE_OPENED event, L5 REJECT, no L8 rows, empty trades_csv pointer, approved_trades=0 |
| Monthly account profit/loss is INR 0 | CONFIRMED within this backtest | Parent run has zero accepted trades; capital curve has only its initial point and identical final balance |
| The later -17.153 engine stop is an INR account loss | REFUTED | ExecutionEngine.update_trade writes raw signed price movement; veto prevents journal entry; account unchanged |
| A fresh standalone one-month backtest was executed | REFUTED | This is a calendar-month extract of the existing continuous run |

## Scope and provenance

Month: [2026-08-01 00:00, 2026-09-01 00:00) UTC. Observed August rows: 2026-08-02 22:00:00 through 2026-08-31 23:45:00 UTC. August was the stated default pending optional preference.
Source run: run_20261028_220044. Trace run: lt_20261028_220046_XAUUSD. Artifact root: results/equation_validation/2026-10-28/run_20261028_220044_XAUUSD__20260802..20260924_v2_htfcrt_2026_08_7de09f62. Source corpus has 3,578 rows overall; SHA256 abdad91e99100635d4f5ebf8f6c760ad2a7f8be97ed0bb032e0d891394453448. Canonical timestamps were obtained from the existing corpus authority, without manual clock conversion. Month grouping uses UTC, not the raw broker-date string.
Account currency label is supported by BacktestConfig using AccountRules.capital_inr, with initial capital 100000 in the recorded configuration dump and summary. No new sizing or P&L formula was implemented.
Shared source/config remain dirty. This analysis reads recorded artifacts and is not a performance comparison or rerun against current code.

## Equation to money

1,940 bars -> 78 without L3 evaluation -> 1,862 evaluated state bars -> 2 soft-confirmation starts -> 1 off-session rejection and 1 built candidate -> 1 account-admission veto -> 0 accepted account trades -> INR 0 realized profit/loss.
Account path in source: post-open gates permit TradeJournal.on_trade_opened only when all veto flags are false (backtest_v2.py:4255); on_trade_closed requires an open journal record (backtest_v2.py:1407) before apply_trade books money (backtest_v2.py:1462). Engine stop arithmetic is separate (crt_engine_v2.py:2864).

## Important events in chronological order

Timestamps below are recorded candle labels; they are not broker fill timestamps. Both UTC and IST are retained.

| UTC candle label | IST label | What happened | Booked account P&L | Account balance |
|---|---|---|---|---|
| 2026-08-13 04:00:00 | 2026-08-13 09:30:00 | Retest locked; soft confirmation begins | INR 0 | INR 100,000 |
| 2026-08-13 04:15:00 | 2026-08-13 09:45:00 | Rejected off-session | INR 0 | INR 100,000 |
| 2026-08-28 06:45:00 | 2026-08-28 12:15:00 | Retest locked; soft confirmation begins | INR 0 | INR 100,000 |
| 2026-08-28 07:00:00 | 2026-08-28 12:30:00 | SHORT candidate CRT-0001 built at 4600.8; SL 4617.953; TP1 4583.647; TP2 4566.494 | INR 0 | INR 100,000 |
| 2026-08-28 07:00:00 | 2026-08-28 12:30:00 | Scoring gate rejected CRT-0001: decision / weak_setup | INR 0 | INR 100,000 |
| 2026-08-28 13:45:00 | 2026-08-28 19:15:00 | Internal candidate stopped; engine price move -17.153; no journal trade | INR 0 | INR 100,000 |

The rejected candidate remained in EXECUTION on 26 subsequent bars through 13:30 UTC on 28 August; the recorded stop/reset is at 13:45 UTC. Do not turn its internal loss into account money. Whether this occupancy should be released after veto remains EQV-01/EQC-07 for design discussion.

## Every day, in order

Daily money columns are reconciled constant-account inferences: no trade was admitted anywhere in the parent run. They are not per-day balance snapshots. Days with no bars are labelled only as no recorded rows.

| UTC date | Bars | Evaluated bars | Built candidates | Admission vetoes | Accepted trades | Realized P&L INR | End balance INR |
|---|---|---|---|---|---|---|---|
| 2026-08-01 | 0 | 0 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-02 | 8 | 0 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-03 | 92 | 22 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-04 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-05 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-06 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-07 | 84 | 84 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-08 | 0 | 0 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-09 | 8 | 8 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-10 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-11 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-12 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-13 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-14 | 84 | 84 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-15 | 0 | 0 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-16 | 8 | 8 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-17 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-18 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-19 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-20 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-21 | 84 | 84 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-22 | 0 | 0 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-23 | 8 | 8 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-24 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-25 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-26 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-27 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-28 | 84 | 84 | 1 | 1 | 0 | 0 | 100,000 |
| 2026-08-29 | 0 | 0 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-30 | 8 | 8 | 0 | 0 | 0 | 0 | 100,000 |
| 2026-08-31 | 92 | 92 | 0 | 0 | 0 | 0 | 100,000 |

## Checks and limits

Scoped checks pass: source-corpus hash matches the run, unique canonical bar timestamps, 31 daily dates ordered, daily bar/evaluation totals reconcile, event chronology ordered, config/summary initial capital agrees, no L8 acceptance and zero-trade P&L reconciles with account balance.
Required documentation baseline remains 16 passed / 1 failed / 1 warning on three previously observed stale citations. Construction completion is assessed separately in the companion validation artifact; this result does not close successful-trade checks, change the strategy or certify profitability.
Next equation work: explain the two confirmation paths and the weak_setup veto, then resolve the existing veto/state contract before any runtime change. Do not relax gates merely to produce trades.

