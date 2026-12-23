# Account D pass equation with the daily limit, the time and the 5 trading days (2026-12-23)

**A pass chance is not evidence that a rule works.** With no edge at all, about one account in three still passes both phases.

    P  = (1 − e^(−t·L)) ÷ (1 − e^(−t·(L + U)))  ×  (1 − q)^days
    N  = (C(L + U) − C(L)) ÷ m          C(x) = x·(1 + e^(−t·x)) ÷ (1 − e^(−t·x))
    months = N ÷ n + wait

    t = 2m ÷ s²     U = Target ÷ Risk + W ÷ 2     L = 600 ÷ Risk     m = w·W − (1 − w)·Z
    if m = 0:  P = L ÷ (L + U)  and  N = ((L + U)² − L²) ÷ (3·s²)

| Letter | Meaning | Source | Value |
|---|---|---|---|
| Target, 600 | profit needed, largest total loss | account D record | $480 then $300, $600 |
| Risk | money risked per trade | choice | $45, $60, $90 |
| w, W, Z | share of wins, average win, average loss | trades | 43.5%, 1.87R, 1.02R |
| m, s | average result, spread of results | trades | +0.239R, 1.46R |
| N, n | average trades to pass, trades a month | equation, trades | see below, 7.0 |
| q | chance that a trading day has K losses, K = the first number of losses above $300 | equation | 0 |
| days | trading days in the phase, N ÷ trades per trading day | equation | |
| wait | average trading days added by the 5-day minimum | equation | 0 to 0.8 |

W ÷ 2 is new: the trade that crosses the target lands about half a win past it. Without it the equation was up to 7 points too high.

## Results
Trades: the 292 realistic backtest trades of the frozen 30-minute gold rule (`realistic_trades.json`). Other averages change the share of wins only.
Replay: 3,000 random accounts per row through `core.firm_rules.payout_path` with the `firm_legal` policy, real entry dates, no time limit.

| Risk | True average R | Phase 1 | Phase 2 | Both, equation | Both, replay | Months, equation | Months, replay | 9 in 10 passes within, phase 1 / 2 |
|---|---|---|---|---|---|---|---|---|
| $45 | +0.239 (backtest) | 95% | 96% | 91% | 92% | 10.2 | 6.1 + 4.0 | 13 / 9 |
| $45 | +0.12 (half) | 83% | 86% | 71% | 70% | 13.7 | 8.3 + 5.0 | 18 / 12 |
| $45 | +0.024 (repeated search) | 60% | 69% | 42% | 41% | 15.7 | 9.7 + 5.7 | 21 / 13 |
| $45 | 0 (no edge) | 53% | 64% | 34% | 34% | 15.8 | 9.9 + 6.1 | 21 / 15 |
| $60 | +0.239 (backtest) | 91% | 92% | 83% | 84% | 7.0 | 4.2 + 2.8 | 9 / 6 |
| $60 | +0.12 (half) | 77% | 81% | 62% | 62% | 8.5 | 5.2 + 3.3 | 11 / 8 |
| $60 | +0.024 (repeated search) | 58% | 67% | 39% | 40% | 9.2 | 6.0 + 3.3 | 13 / 8 |
| $60 | 0 (no edge) | 53% | 63% | 33% | 32% | 9.2 | 5.5 + 3.6 | 12 / 8 |
| $90 | +0.239 (backtest) | 82% | 85% | 69% | 71% | 3.9 | 2.2 + 1.5 | 5 / 3 |
| $90 | +0.12 (half) | 69% | 74% | 51% | 52% | 4.3 | 2.4 + 1.6 | 5 / 3 |
| $90 | +0.024 (repeated search) | 55% | 64% | 35% | 36% | 4.5 | 2.7 + 1.7 | 6 / 4 |
| $90 | 0 (no edge) | 52% | 61% | 31% | 32% | 4.5 | 2.4 + 1.7 | 5 / 4 |

Largest gap to the replay: 1.3 points for both phases, 2.4 points for one phase, 0.3 months. Months are averages over accounts that pass.

## What each rule changes
- **$300 daily limit:** nothing here. It takes 7 losses in a day at $45, 5 at $60 and 4 at $90, and this rule never made more than 2 trades in a day. No replay
  ended on it. With two trades a day it starts to matter above about $147 of risk. (1 − q)^days is for a trader who never holds back;
  the replay's own cap refuses or shrinks such a trade first.
- **5 trading days:** almost nothing at $45 and $60. At $90 two or three wins can reach the target, which adds under one trading day on average.
- **Time:** this is the real cost of small risk. FundedNext sets no time limit.

## Limits
Trades are taken as independent, and the same size every time; lot steps, and stops too wide for 0.01 lots, are ignored here and added in [the lot size step](../account_d_lot_size_20261224/README.md). Results are not net of the challenge fee.

    PYTHONPATH=src python -m research.account_pass_equation docs/analysis/account_d_pass_equation_20261223/realistic_trades.json --risk 45 60 90 --mean 0.12 0.024 0 --runs 3000
