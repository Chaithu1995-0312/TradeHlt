# The 30-minute gold and account D equation in FM words

Owner, 2026-12-24: register FM ids for the parts that had none. This is the frozen rule ASIAN-CONT-XAUUSD-M30-V1 followed by the account D pass equation (C10.8). Every letter now has a registered id. **The rule is not proven to make money; an FM id is not evidence.**

```
run    = same_direction_run                                  FM-340
S      = +1 if run >=  3 and close > pdh_level               FM-341  (FM-340, 088, 149, 150, 051)
         -1 if run <= -3 and close < pdl_level
          0 otherwise, or outside 00:00-07:00 UTC
Entry  = close                                               FM-088
Stop   = close - 2 x S x atr_absolute                        FM-074
Target = close + 2 x S x |close - Stop|                      FM-245 (first-target form, multiple 2)
nights = swap_nights_held                                    FM-342
k      = entry leg + exit leg - swap x nights                FM-343  (cost model SEM-015)
R      = (S x (X - Entry) - k) / |Entry - Stop|              FM-344
m      = w x W - (1 - w) x Z                                 FM-345
Lots   = Risk / (100 x |Entry - Stop|), rounded down         FM-249
P      = chance to pass one phase                            FM-346
N      = average trades to pass                              FM-347
months = N / trades per month + wait                         FM-348
```

X is the stop, the target, or the close after 48 candles, whichever comes first; `execution.primitives.forward_walk.walk_prices` decides it (SEM-017). The full formulas for P, N and months are in `research.account_pass_equation`.

**Lot size.** Rounding down to 0.01 lots risks less than planned and skips a stop too wide for 0.01 lots. `research.lot_size_equation` turns m, W, Z, s and the trades per month into their real-lot values, and P, N and months then use those: [method and results](../analysis/account_d_lot_size_20261224/README.md).

**New ids and their code.** FM-340 to FM-344 are in `src/research/equation_words.py`; FM-345 to FM-348 are existing outputs of `src/research/account_pass_equation.py`. The registry rows are in `configs/formulas/market_ontology.yaml`.

**Check on the gold file** (May 2023 to November 2026, 84,390 candles of 15 minutes): the words gave the same S as the locked rule on all 37,695 candles where it could trade, with 293 signals. The R of all 292 closed trades is the same (largest difference 1e-13). The last trade was still open when the file ended.

**Not changed.** `src/research/asian_continuation.py` and the other files locked by the forward test. The new file restates that rule and is held to it by `tests/research/test_equation_words.py`. The words are not search inputs, not model features and not read by the engine or the live rail.
