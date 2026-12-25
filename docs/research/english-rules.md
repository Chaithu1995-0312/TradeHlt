# Trading rules in English that run

A rule is written once, in English. That text is what a person reads and what the computer runs.
Anything the language does not know is refused with its line number.

- Rules: [`configs/research/rules_in_english.txt`](../../configs/research/rules_in_english.txt)
- Words: [`configs/research/rule_words.yaml`](../../configs/research/rule_words.yaml)
- Reader: `src/research/rule_language.py`. Values of the words: `src/research/rule_words.py`
- Tests: `tests/research/test_rule_language.py`

Research only. A rule that is accepted here can be run. It is not proven to make money, and every rule that is
tested for profit still counts as one more try (`configs/research/rules_tried.json`).

## One rule

```
Rule S3b: Breakout with volume, older words
  Buy when all of:
    break of structure is not no break
    close is more than 0.5 atr above last swing high price
    volume ratio is at least 1.3
    trend bias is not bearish
  Sell when all of:
    break of structure is not no break
    close is more than 0.5 atr below last swing low price
    volume ratio is at least 1.3
    trend bias is not bullish
  Count: every candle
  Enter: open of the next candle
  Buy stop: close minus last swing high price plus 1 atr
  Sell stop: last swing low price minus close plus 1 atr
  Target: 2.5 times the stop
  Leave after: 48 candles
```

Every part must be there. A rule without a stop is refused, because the reader must never fill in a value alone.

| Part | What it can say |
|---|---|
| Buy when / Sell when | `all of:` or `any of:`, then one condition per line |
| Count | `every candle`, `first candle only` (not again while the same side stays true), `not right after a signal` |
| Enter | `open of the next candle` |
| Stop | a distance: `1 atr`, or `Buy stop:` and `Sell stop:` |
| Target | `2 times the stop`, or a price in `Buy target:` and `Sell target:` |
| Leave after | `48 candles` |

Lines under a list are indented. Lists can hold lists, and the three kinds are `all of:`, `any of:` and `none of:`.
Put `one candle ago, ` in front of a list to look at the candle before.

## The shapes of a condition

| Shape | Example |
|---|---|
| compare | `close is above ema slow`, `rsi 14 is at most 30` |
| range, both ends included | `hour of day is between 0 and 6` |
| gap between two prices | `next level above is at least 3 atr above close` |
| near a price | `close is within 0.25 atr of fvg zone high` |
| state | `trend bias is bullish`, `trend bias is not bearish` |
| yes or no | `double sweep is no` |
| value there or not | `pdh level is missing`, `pdh level is known` |
| last time something happened | `the latest liquidity sweep was sell side sweep` |
| candle before | `last swing low price one candle ago` |
| another rule | `rule G1 says buy` |

Sums use `plus`, `minus`, `times`, `divided by` and round brackets.

Names save repeating: `Let swing range be last swing high price minus last swing low price`, and
`Phrase price just outside a zone means any of:` followed by conditions.

## Laws, the same for every rule

1. Only finished candles are read.
2. A comparison with a missing value is false. To act on a missing value, say `is missing`.
3. If buy and sell are both true on one candle, there is no signal.
4. A signal whose stop or target is on the wrong side of the close is dropped.
5. A price, a distance in dollars, a distance in atr and a plain number are different kinds. Mixing them is refused:
   `macd line is above 0.5` must say `0.5 dollars`. Zero needs no unit.
6. `and` and `or` on one line are refused, because English does not say which goes first. Use a list.
7. Words for a signed distance are refused, because plus and minus differ from word to word (this is how rule N8
   was once tested wrongly). Name the price instead: `pdh level is at least 2 atr above close`.

## Words

Each word is the name of a row in the FM registry, written with spaces. `check_words()` fails if a name does not match
its FM row, or if a column of the feature table belongs to another FM. Several columns carry an old word's name and a
newer word's values, so a name alone is not enough. To add a word, add one line to `rule_words.yaml`, with a function
in `rule_words.py` only when no column holds it.

## Older words

Some words have an older and a newer formula, and the owner's standard for new rules is the newer one
([`FM_CANONICAL_WORD_POLICY.md`](../governance/FM_CANONICAL_WORD_POLICY.md)). A new rule that uses the older word is
refused, also when the word comes in through a shared name or a quoted rule, and the message names the word to use.

| Older word | A new rule says |
|---|---|
| break of structure | break of structure event |
| change of character | change of character structure |
| sideways | sideways range bound |
| higher high, lower low | higher high sequence, lower low sequence |
| liquidity sweep, sweep detected, double sweep, candles since sweep | the same with `e01` at the end |
| retest depth | retest depth level |
| crt vote score with older sweep words | crt vote score |

Seven rules keep their older words, because they repeat a result that is already on record: N6, N7, S1b, S3b, S10b, N7b
and N9b (`past_rules` in `rule_words.yaml`). The list is closed. Their text and signals did not change.

Being the standard formula does not mean the name fits. For the full meaning of the name there are stricter words:
`break of structure first close` and `level break first close` (a level breaks once), `level retest touch` (price left
the level, then came back), `sideways inside range` (off once price closes outside), and `sweep beyond noise of a high` /
`of a low` (the wick goes at least 0.1 ATR past the level). They say more, and none is shown to earn more.

## Testing a rule

    PYTHONPATH=src python -m research.honesty_gate run INPUT.json english:RULE[,RULE] CORPUS_M15.csv OUT_DIR

This hands the rule to the honesty gate as it is written: its signals, its stop, its target and its longest hold. A
target that is a price works too. It is traded as its distance from the signal candle's close, measured from the next
open. The run is refused when the input's hold differs from "Leave after" or the input excludes hours. The text of the
rules is part of the evidence. **Every new rule run this way counts as one more try.** Allow about 25 minutes on the
full gold file, because the gate works everything out again on about 20 shortened files to catch a look into the future.

Checked without reading profit: on the whole gold file the 36 rules give the signals, stops and targets their code gave,
except 581 extra signals in the first two weeks, where the old code still waited for more candles. With the file cut after
9,000 and after 23,456 candles, no earlier signal changed.

## How it was checked

The language was written using one year of gold only (30-minute candles, 2024-11-21 to 2025-11-20), then locked, then
compared once on the next year (2025-11-21 to 2026-11-20). The comparison is the English rule against the signals the
existing code of the same rule gave: same candle, same side, same stop, same target. No profit was read.

| Year | Candles | Signals | Rules that match exactly |
|---|---|---|---|
| Learning | 11,820 | 37,193 | 36 of 36 |
| Testing, run once after the lock | 11,808 | 36,501 | 36 of 36 |

Stops and targets agree to within rounding (less than one part in a million). Where a word is a score or a band that
TradeHlt already calculates, the English rule calls that same code, so the match there proves the sentence around the
word and not the word itself. In the learning year three first drafts were wrong and were corrected: S12 (a level equal
to the close), S15 (the sell side was mirrored wrongly) and N3b. Two of the old descriptions did not say all that
their code did:

- N3b said "the sweep is of the low". The code judges both sides, and drops a candle that sweeps both.
- S14 never said that a confirming candle cannot also start the next signal. It is now `not right after a signal`.

## Limits

- S16 and S17 aim at a price. Their results on record used a fixed target instead, so they are not results of the text.
- One entry per signal, at the next open. No partial exits, trailing stops, open-position checks or lot sizes.
- It gives signals only. Costs, fills and account D are handled by the existing parts.
- It has been compared on 30-minute gold only.
- A rule can match its code and still mean something else than its title. The match proves the text, not the idea.
