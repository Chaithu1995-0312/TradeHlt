# E-ASIAN-CONT-XAUUSD-M30-V1-FORWARD

Registered 2026-12-22, before the first live paper trade. Paper only. Terms a program reads are in `test.json`; if the two
differ, `test.json` wins.

## Question
Does the frozen rule ASIAN-CONT-XAUUSD-M30-V1 have a mean net R above zero on trades it was not found on?

**Backtest profit and account-challenge pass chance are not evidence** and are not used or reported by this test.

## 1. What is frozen
The rule and its numbers, the paper runner, this test, the risk setting and the costs. `freeze.json` holds their SHA-256
hashes and a hash of the trades the rule takes on a fixed made-up series, which catches a change in shared code. The
runner refuses to start if any of them differ. A change to the rule, costs, looks or bounds is a new test id and the count
starts again at zero. A repair that leaves every recorded trade the same may be re-locked, with a dated note here.

## 2. Which trades count
- **Counted:** every signal from 2026-12-23 00:00 UTC whose entry was recorded within 60 seconds of the signal candle
  closing, in time order, from the first output folder used. Starting a second folder does not start a second test.
- **Late entries** (PC off, feed down): not counted, but always reported. A pass also needs the mean with late entries
  included to be above zero, so missing trades cannot create a pass.
- **Too small for the lot size** at $45: counted in R, because R does not depend on size. Reported separately. In the
  backtest leaving them out raised the average, so leaving them out here would favour the rule.
- **PC off while a trade was open:** counted. The result is rebuilt from the candles after a restart.
- **Result cannot be rebuilt** (PC off for about three weeks or more): counted as a full stop-out with costs. Signals inside such
  a gap are not seen at all; they must be replayed from an export and added to this note before the next look.

## 3. What is measured
Judged R per trade: entry at the broker's recorded ask (buy) or bid (sell), exit at the rule's exit price, less $0.04 commission
a side, $0.18 slippage at entry, $0.18 at a stop or time exit, the recorded spread on a sell's exit (at least $0.09), and
swap, divided by the stop distance. No recorded quote: a $0.09 spread is used and the trade is reported. Known gap: a sell's
stop triggers on the candle's bid price, so a stop touched only by the ask is missed.

## 4. When it is judged
The lower confidence bound is mean - z x standard error. It is one-sided at 5% for the whole test, all looks together.

| Look (counted trades) | z | SUPPORTED if lower bound above 0 | Stop as futile if mean R is |
|---|---|---|---|
| 65 | 3.47 | yes | -0.10 or less |
| 130 | 2.46 | yes | 0 or less |
| 195 | 2.01 | yes | +0.05 or less |
| 260 (last) | 1.74 | yes, else NOT_SUPPORTED | |

Nothing is decided between looks, and the report shows no average until a look. The first final result stands. If 260 trades
are not reached by 2030-12-31 and no result was final, the result is INSUFFICIENT.

## 5. The 3,854 rules
The Deflated Sharpe Ratio (0.20 on realistic fills, 0.95 needed) applies to the backtest, where the best of 3,854 rules was
picked. This test uses new trades and one rule fixed beforehand, so it is one test and needs no 3,854-rule correction. It does
need a correction for its own four looks, which the z values contain. That holds only while this rule is not swapped or tuned.

E-CRT-SWEEP-XAUUSD-V1 is a second registered forward test, also at 5%. If neither rule works, the chance that at least one passes
is about 10%. A pass here must be reported together with that test and any later one.

A pass is not certainty. If one in ten rules found this way had the full +0.239R edge and the rest had none, about two in three passes would be real.

## 6. Size and power
Simulated 100,000 times from the 292 realistic backtest trades (standard deviation 1.46R), with the hit rate shifted to each edge.

| True mean R | Chance of SUPPORTED | Average trades used | Trades for 80% power with one look |
|---|---|---|---|
| 0 | 4.3% | 156 | |
| +0.12 (half) | 35% | 202 | 921 |
| +0.239 | 81% | 192 | 232 |

At 6.8 signals a month, 260 trades take about 38 months if none are missed. If the true edge is half the backtest's, this test will
probably miss it, so NOT_SUPPORTED or STOPPED_FUTILE means "not shown", not "proven zero".

## 7. After the result
SUPPORTED grants no trading authority. Real orders or a config change still need the owner's decision and TradeHlt's own gates.
The feed is the ICMarkets demo account, so a pass is about those prices, not FundedNext's.
