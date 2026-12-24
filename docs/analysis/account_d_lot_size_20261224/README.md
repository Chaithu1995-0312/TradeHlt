# Account D pass equation with real lot sizes (2026-12-24)

**A pass chance is not evidence that a rule works.** This adds the size step (FM-249) between the trade result and the account in [the pass equation](../account_d_pass_equation_20261223/README.md). Entry, stop and target do not change.

    Lots = Risk ÷ (100 × stop distance), rounded down to 0.01; below 0.01 there is no trade
    b    = Lots × 100 × stop distance ÷ Risk          real risk ÷ planned risk
    f    = share of signals that open

    m' = avg(b)·m     W' = avg(b)·W     Z' = avg(b)·Z     n' = f·n
    s' = √( avg(b²)·(s² + m²) − m'² )

P, N and months then use the values with a dash. 100, 0.01, 0.01 and the 10-lot cap are `instrument_specs.XAUUSD` in the active config.

## Results
Trades: the same 292. Stops: `stop_distances.json`, the stop distance of each of those trades; the table uses the 86 of 2026, because gold's moves are now larger.
Replay: 300 random accounts per row through `core.firm_rules.payout_path`, each trade scaled by a stop drawn at random.

| Planned risk | Signals that open | Average real risk of a signal | True average R | Both phases, planned risk | Both, real lots | Both, replay | Months, planned risk | Months, real lots | Months, replay |
|---|---|---|---|---|---|---|---|---|---|
| $45 | 72 of 86 | $27.5 | +0.239 (backtest) | 91% | 96% | 97% | 10.2 | 17.5 | 16.4 |
| $45 | | | +0.12 (half) | 71% | 80% | 85% | 13.7 | 26.3 | 25.8 |
| $45 | | | +0.024 (repeated search) | 42% | 45% | 48% | 15.7 | 32.5 | 31.3 |
| $45 | | | 0 (no edge) | 34% | 35% | 39% | 15.8 | 32.9 | 30.7 |
| $60 | 79 of 86 | $42.9 | +0.239 | 83% | 90% | 92% | 7.0 | 10.5 | 10.4 |
| $60 | | | +0.12 | 62% | 69% | 69% | 8.5 | 13.8 | 14.3 |
| $60 | | | +0.024 | 39% | 41% | 44% | 9.2 | 15.5 | 15.1 |
| $60 | | | 0 | 33% | 34% | 31% | 9.2 | 15.6 | 15.1 |
| $90 | 83 of 86 | $72.4 | +0.239 | 69% | 75% | 75% | 3.9 | 5.2 | 5.0 |
| $90 | | | +0.12 | 51% | 55% | 58% | 4.3 | 5.9 | 6.1 |
| $90 | | | +0.024 | 35% | 37% | 33% | 4.5 | 6.2 | 6.1 |
| $90 | | | 0 | 31% | 32% | 31% | 4.5 | 6.3 | 5.7 |

Largest gap to the replay: 5 points and 2.2 months. A replay of 300 accounts is itself uncertain by about 6 points.

Rounding down risks less than planned. The account passes a little more often, but takes 1.3 to 2.1 times as long.

## Limits
- The 0.01 smallest lot and lot step are the configured values, not measured at the broker.
- Stop size is taken as unrelated to the result of the trade.
- Trades are taken as independent. The challenge fee is not included.

    PYTHONPATH=src python -m research.lot_size_equation docs/analysis/account_d_pass_equation_20261223/realistic_trades.json docs/analysis/account_d_lot_size_20261224/stop_distances.json --risk 45 60 90 --mean 0.12 0.024 0 --year 2026 --runs 300
