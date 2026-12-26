# Backtest honesty gate

Runs a rule, or a family of rules, through one walk-forward and says whether the result is worth a human review. Research only: a pass is not permission to trade, and nothing in the runtime reads it.

```
pip install -e .[honesty_gate]
set PYTHONPATH=src
python -m research.honesty_gate run INPUT.json module:function CORPUS_M15.csv OUT_DIR
python -m research.honesty_gate run INPUT.json english:RULE CORPUS_M15.csv OUT_DIR      # a rule from rules_in_english.txt
python -m research.honesty_gate check OUT_DIR/evidence.json      (exit code 1 unless it passes)
python -m research.honesty_gate count                            (rules tried so far on each set of candles)
mlflow ui --backend-store-uri sqlite:///results/mlflow/mlflow.db
```

MLflow and OpenTelemetry are required: without them the gate stops before it runs.

`run` prints the file it really read. TradeHlt's loader sends every XAUUSD M15 request to the registered file.

## Writing a rule

A rule only says when, which way and how far the stop is. The engine does the entry, exit and costs.

```python
def my_rules(candles, names=None):           # names: only these rules are needed (None = all)
    return {"rule A": Signals(side, stop_distance, target_r=2.0)}   # one value per candle; target_r may be too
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
| Luck | Two-sided 95% backtest interval (weeks resampled), t-test and Deflated Sharpe, with the number of rules tried as a required input that is checked against the count |

## Three kinds of evidence

| Kind | When | Can it pass? |
|---|---|---|
| `FORWARD` | The rule was frozen before the first test candle | Yes; it counts as one test |
| `NESTED` | A family, picked again inside every training window | Yes; rules dropped before the run still count |
| `IN_SAMPLE` | One rule on data that existed when it was chosen | Never. Cutting that data into folds does not make it out-of-sample |

`check` recomputes every number from the recorded trades, so an edited summary fails. The limits are in `configs/research/honesty_gate_policy.json` and can only be made stricter.

A rule that fails is a research result, not a broken build. CI tests the gate itself. Use `gate.assert_admissible(path)` where a rule asks for admission.

## How the number of rules tried is counted

`rules_tried_total` is still typed in the input, but `run` checks it before any profit is computed. It must equal the rules already on record for these candles plus the new ones in this run. If it does not, the run stops (exit code 2), says the right number and counts nothing.

- **The record is the review log** described below. A run adds a `RULES_TRIED` line before scoring, so a run that crashes still counts. MLflow shows the number as a metric; it is a copy that nothing reads back, so deleting it changes nothing.
- **The starting number is in git:** `configs/research/rules_tried.json`. Gold starts at 4,387 = 3,857 candle patterns + 10 filters + 28 movement-size rules + 273 FM tests + 37 written rules + 41 changes to the frozen gold rule + 32 line-crossing rules + 56 buy-after-a-fall rules + 4 down-time rules + 44 down-up-down rules + 1 test of a local AI model's direction view + S16 and S17 with their price targets + 2 rules on a larger AI model's view (none passed). The CRT studies and the other gold tests in `docs/current-findings.md` are not in it, so the real number is higher. The fifteen gate runs it covers are listed by hash and do not count again.
- **A count belongs to a set of candles,** listed by file hash. An unlisted file is refused. Add a new export to the entry whose period it overlaps and its count continues. A second entry for the same instrument must say why its candles are different.
- **The same rule is not counted twice.** A rule is recognised by its signals, stops, target, timeframe and session limits, not by its name. Changing only costs is not a new rule. Rules inside the starting number have no fingerprint, so running one of those again counts as new.
- **Tries made elsewhere:** type the higher total and name them with `--extra-tries "..."`. The log cannot be edited, so a total that is too high stays.
- **A run made elsewhere** (`gate-record`) counts all its rules as new. If its total was too low it is recorded as `FAIL`, whatever its score. `check` and `gate.assert_admissible` apply the same test.

The log is in `results/`, which is not in git. A second checkout, or a deleted log, starts again from the number in `rules_tried.json`; raise that number when a count must be shared.

## Where verdicts are recorded

Every `run` adds one line to the review step's log, `results/local_research/hypothesis_admissions.jsonl`, whether it passed or not. Each line carries the hash of the line before, so an edit shows. To add a run made elsewhere, or the two gold runs kept in `runs/`:

    python -m tradehlt_research gate-record --evidence docs/research/honesty-gate/runs/frozen_rule.evidence.json
    python -m tradehlt_research gate-record --evidence docs/research/honesty-gate/runs/full_search.evidence.json
    python -m tradehlt_research review-log

`frozen_rule` (one fixed rule, `IN_SAMPLE`) and `full_search` (the search repeated in every fold, `FAIL`) are different runs and get separate lines.

- **Review:** `review --evidence PATH` judges the file again and stores the verdict with the decision. A person cannot admit with evidence that does not pass. The hold-out check is still required. Without `--evidence` the decision says `NOT_SUPPLIED`.
- **Research agent:** it can read recorded verdicts (`read_gate_verdicts`). It has no tool that starts a backtest, because each run is another rule tried.

`configs/research/measurement_result_log.jsonl` is not used. A line there says that a measurement contract sealed beforehand was executed, and these runs had none.

## Not the forward test

The interval here is a two-sided **backtest interval**. The forward test of the 30-minute rule (E-ASIAN-CONT-XAUUSD-M30-V1-FORWARD) is decided only by its own pre-registered one-sided bound, looks and z values. No number from this gate enters it.

An interval above 0 is not enough: `ci_low > 0` alone would have wrongly passed the 30-minute rule.

## Rule counts and scores on record

| Count | What it is |
|---|---|
| 3,857 | Rules in the pattern search with at least 300 signals. The gate re-picks among all of them |
| 3,844 | Those with at least 200 trades, which the original search scored; 13 were not scored |
| 3,854 | 3,844 plus 10 filters tried on the chosen rule. Used by the pre-registration and for the fixed rule here |
| 3,867 | 3,857 plus the same 10 filters. Declared for the repeated search |
| 11 | What the repeated search's Deflated Sharpe corrects for: the 10 filters plus the one picking procedure. The 3,857 are re-picked on past data in every fold, so they are not charged twice. Charging all 3,867 gives 0.0005 instead of 0.10; both fail |

| Deflated Sharpe of the 30-minute rule | Trades | Correcting for |
|---|---|---|
| 0.20, original search on realistic fills | all 292, May 2023 to November 2026 | 3,854 |
| 0.42, walk-forward harness | 236 in the test folds, from May 2024 | 3,854 |

0.42 is not an improvement. The first fold needs training data, so the 56 earliest trades, which averaged -0.10 R, fall outside the test folds. On all 292 trades the harness gives 0.22, and the realistic fills on the same 236 trades give 0.41. The week bootstrap plays no part in this score.

## Limits

- `rule_frozen_at` is the researcher's word, and so are tries made outside the gate: it can only count what it runs.
- The look-ahead check samples 20 candles. It can miss a leak that changes very few signals.
- Models that must be fitted are not supported: rules are computed once over all candles and only the pick is repeated.
- Spread is one flat number, not the spread of each candle. There is no tick data to settle ties.
- With `unit_step` set (gold trades in 1 oz steps), a small account often cannot size within 1%, and the run stops.

## Check of the statistics, 2026-12-22

On 500 random price series with the average result set to zero, the lower bound was above 0 in 3.0% of runs (2.5% expected), and 1.8% met all the statistical limits.
