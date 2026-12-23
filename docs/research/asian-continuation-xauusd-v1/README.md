# ASIAN-CONT-XAUUSD-M30-V1: Asian-hours continuation on gold

**PAPER ONLY, NOT PROVEN, OFF BY DEFAULT.** No engine, gate, live rail or production config uses it.

**Rule.** XAUUSD 30-minute candles built from M15. Between 00:00 and 07:00 UTC, when the last three candles all closed the
same way (an unchanged close counts as up) and the last one closed beyond the previous market day's high (buy) or low
(sell), enter at that close. Stop 2 x ATR14, target 4 x ATR14, out after 48 candles, one trade at a time. Every number is in
`specification.json`; the code is `src/research/asian_continuation.py`.

**Result on the file it was found on** (2023-05-01 to 2026-11-20, 84,390 M15 candles): 293 trades, +0.263 R after costs
and swap, t 3.18, win rate 44.7%, largest drawdown 12.5 R.

**Why it is not proven.** It is the best of 3,854 rules tried on that same file. Pure luck gives a best rule this good
about two times in three (p 0.66). Only candles it was not found on can test it. Do not change the rule before that; a
change is a new strategy id.

**Replay on paper** (from the TradeHlt root, corpus declared in the dataset and clock registries):

    PYTHONPATH=src python -m research.asian_continuation --paper <XAUUSD_M15.csv> <new output dir>

It writes `trades.csv` and `summary.json`; `reference_differences` lists any difference from `reference_trades.csv`, the 293
trades of the standalone study. The last reference trade was still open when the file ended, so the study valued it at
the final price and the paper replay reports it as the open position. On a different or longer file differences are expected.

`freeze.json` holds the SHA-256 of the files here.
