# Backtest honesty gate

Runs a rule, or a family of rules, through one walk-forward and says whether the result is worth a human review. Research only: a pass is not permission to trade, and nothing in the runtime reads it.

```
pip install -e .[honesty_gate]
set PYTHONPATH=src
python -m research.honesty_gate run INPUT.json module:function CORPUS_M15.csv OUT_DIR
python -m research.honesty_gate check OUT_DIR/evidence.json      (exit code 1 unless it passes)
mlflow ui --backend-store-uri sqlite:///results/mlflow/mlflow.db
```

`run` prints the file it really read. TradeHlt's loader sends every XAUUSD M15 request to the registered file.

## Writing a rule

A rule only says when, which way and how far the stop is. The engine does the entry, exit and costs.

```python
def my_rules(candles, names=None):           # names: only these rules are needed (None = all)
    return {"rule A": Signals(side, stop_distance, target_r=2.0)}   # one value per candle
```

`side` and `stop_distance` at candle i may use candles 0 to i only. [`example_input.json`](example_input.json) is a complete input file.

## What each problem is stopped by

| Problem | Stopped by |
|---|---|
| Entry at a price already gone | `entry_offset` accepts only 1, the engine fills at the next open, and signals are re-run on cut-off data |
| Costs left out | Every `CostModel` field is required; slippage under 0.5 bps is refused; break-even slippage is reported |
| Stop and target in one candle | Both outcomes are recorded; the stop-first one is judged |
| Uneven risk | `PositionSizing` refuses a trade more than 1% off target risk |
| Session and rollover | `SessionFilter` is required; swap nights follow the market calendar; results are split by hour |
| Luck | Week bootstrap interval, t-test and Deflated Sharpe, with the number of rules tried as a required input |

## Three kinds of evidence

| Kind | When | Can it pass? |
|---|---|---|
| `FORWARD` | The rule was frozen before the first test candle | Yes; it counts as one test |
| `NESTED` | A family, picked again inside every training window | Yes; rules dropped before the run still count |
| `IN_SAMPLE` | One rule on data that existed when it was chosen | Never. Cutting that data into folds does not make it out-of-sample |

`check` recomputes every number from the recorded trades, so an edited summary fails. The limits are in `configs/research/honesty_gate_policy.json` and can only be made stricter.

A rule that fails is a research result, not a broken build. CI tests the gate itself. Use `gate.assert_admissible(path)` where a rule asks for admission.

## Limits

- `rules_tried_total` and `rule_frozen_at` are the researcher's word. The gate only refuses a count below the rules it was given.
- The look-ahead check samples 20 candles. It can miss a leak that changes very few signals.
- Models that must be fitted are not supported: rules are computed once over all candles and only the pick is repeated.
- Spread is one flat number, not the spread of each candle. There is no tick data to settle ties.
- With `unit_step` set (gold trades in 1 oz steps), a small account often cannot size within 1%, and the run stops.

## Check of the statistics, 2026-12-22

On 500 random price series with the average result set to zero, the lower bound was above 0 in 3.0% of runs (2.5% expected), and 1.8% met all the statistical limits.
