# Name against definition: when an FM word says more than its formula does

Owner, 2026-12-24. This policy covers **one** word whose name and formula disagree. An older and a newer formula for the same word is a different problem with a different path: [FM_CANONICAL_WORD_POLICY.md](FM_CANONICAL_WORD_POLICY.md).

## The six steps

1. **Market meaning.** What does the word mean in trading?
2. **Rule text.** What does the rule that uses it say it wants?
3. **Formula.** What does the code compute?
4. **Outlier.** Which of the three disagrees with the other two?
5. **Align.** Fix the outlier. When it is not clear which one it is, the rule text decides.
6. **Test.** One fixture on which all three agree.

- **The name is the outlier:** call the word what it computes and stop using it for what its name says. The registry key stays when the engine reads it.
- **The formula is the outlier:** register a new FM. The old one is not edited, because recorded results, the active configuration and the frozen rules read it. The new row names the old one in `stricter_than`, and the chart check then tells a reader who cites the old word.
- **A new number is not invented.** The smallest distance below is `eqh_eql_tolerance_atr` (0.1 ATR) of the active configuration, the distance below which TradeHlt already treats two prices as equal.
- A rule written with the new word is a new rule and counts as one more try. A stricter word is not evidence of an edge.

## The words the first chart check found

"Rate" is the share of the reported fault, on 41,500 gold candles of 30 minutes, before and after. "On" is the share of candles on which the word is on.

| Word | Market meaning | Rule text | Formula | Outlier | Use | Rate |
|---|---|---|---|---|---|---|
| `retest_flag` FM-094 | Price comes back to a level it broke | N6: "sweep, then return to the average" | A sweep in the last 10 candles and the close near the fast average | **Name** | Say "near the fast average after a sweep" (its registered alias `recent_lifecycle_sweep_and_close_near_fast_ema`). For a real retest: FM-362 | On 52.5% → 1.8% |
| Equal highs, lows FM-258, FM-259 | Orders resting beyond two equal swings | N8: no high less than 2 ATR ahead | Stays on after price closed through | **Formula** | FM-363, FM-364 | 52.4%, 45.8% → 0 |
| `sideways` FM-314 | Price moves inside a range | N9: fade the edge of a range | Looks at the swings only, so it stays on after price left | **Formula** | FM-365 | 45.5% → 0 |
| `liquidity_sweep` FM-090 | A push past a level that takes the stops, then back | S10: "price traded above a swing high and closed back below it". It names no distance | Any distance counts, 0.01 USD too | **Formula**, by market meaning | FM-366 | 28.4% → 0 |
| `break_of_structure` FM-308 | A level breaks once | S3: "this adapter does not establish a fresh break" | Counts the same level again after price came back inside | **Formula** | FM-361 (every first break: FM-360) | 25.5% → 0 |
| Fair value gap FM-253 | A visible three-candle gap | N8: near a zone | Any height counts | **Formula** | FM-367 | 20.6% → 0 |

## Limits

- FM-310, the level retest that already existed, is on for 46.7% of candles: it turns on before price has left the level. It is not the word to use for a retest.
- FM-094 itself still reads 52.5%. The rename changes what we call it, not what it computes. The engine keeps reading it.
- FM-366 returns the upper and the lower sweep separately. The signed word still gives +1 when one candle sweeps both, as FM-090 does.
- FM-367 judges the height with the ATR of the candle that completes the gap. The first count used the ATR of the current candle.
- The engine, the active configuration, G1 and the forward test read none of the new words.

- The re-run found a hole the count had missed: the first version of FM-365 came back on when a new swing formed on one side after price had closed through the other (123 of 4,412 candles). Each side now keeps its own state.
- Open: 16% of FM-361 breaks close less than 0.1 ATR beyond the level. The first check did not report this and it is not changed.

Code: `src/research/strict_words.py`. Fixtures: `tests/research/test_strict_words.py`.

## Equal highs and lows, second pass (FM-368, FM-369)

A reader of the two-day chart of 13-14 October 2026 found a pair of highs 1.41 apart shown as equal a day after it formed.

| Step | |
|---|---|
| Market meaning | Two swings that look level when the second one forms. It stays a level until price closes through it |
| Rule text | N8: no high less than 2 ATR ahead. It names no tolerance |
| Formula (FM-363, FM-364) | Judges "equal" with the ATR of the current candle |
| Outlier | **Formula**: the answer changes when later candles grow or shrink |
| Align | FM-368, FM-369: judged once, with the ATR of the candle that published the later swing |
| Test | `tests/research/test_formation_words.py` |

On 41,623 gold candles of 30 minutes (May 2023 to November 2026), equal highs are on for 23.9% (FM-363) and 24.6% (FM-368); 709 candles lose the word and 983 gain it. Equal lows: 25.9% and 26.4%; 832 lose, 1,059 gain. No profit was read.

Code: `src/research/formation_words.py`.
