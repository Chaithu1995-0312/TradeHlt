# E-ASIAN-CONT-XAUUSD-M30-V1-FORWARD

Registered 2026-12-22, amended 2026-12-23 (section 8) and 2026-12-24 (section 9), all before any trade was counted. Paper only. Terms a program reads are in `test.json`; if the two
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
- **Counted:** every signal from 2026-12-26 00:00 UTC whose entry was recorded within 60 seconds of the signal candle
  closing, in time order, from the first output folder used. Starting a second folder does not start a second test.
- **Late entries** (PC off, feed down): not counted, but always reported. A pass also needs the mean with late entries
  included to be above zero, so missing trades cannot create a pass.
- **Too small for the lot size** at $60: counted in R, because R does not depend on size. Reported separately. In the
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
The lower confidence bound is mean - z x sd / sqrt(n): n is the number of counted trades at the look, sd their standard deviation
(dividing by n - 1), z the value below. It is one-sided at 5% for the whole test, all looks together. No other interval decides
this test (note 8.3).

| Look (counted trades) | z | SUPPORTED if lower bound above 0 | Stop as futile if mean R is |
|---|---|---|---|
| 65 | 3.47 | yes | -0.10 or less |
| 130 | 2.46 | yes | 0 or less |
| 195 | 2.01 | yes | +0.05 or less |
| 260 (last) | 1.74 | yes, else NOT_SUPPORTED | |

Nothing is decided between looks, and the report shows no average until a look. The first final result stands. If 260 trades
are not reached by 2030-12-31 and no result was final, the result is INSUFFICIENT.

## 5. The 3,854 rules
The original search's Deflated Sharpe Ratio (0.20 on realistic fills, 0.95 needed; notes 8.1 and 8.2) applies to the backtest, where the best of 3,854 rules was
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
| +0.024 (added 2026-12-23, note 8.4) | 7% | | |
| +0.12 (half) | 35% | 202 | 921 |
| +0.239 | 81% | 192 | 232 |

At 6.8 signals a month, 260 trades take about 38 months if none are missed. If the true edge is half the backtest's, this test will
probably miss it, so NOT_SUPPORTED or STOPPED_FUTILE means "not shown", not "proven zero".

## 7. After the result
SUPPORTED grants no trading authority. Real orders or a config change still need the owner's decision and TradeHlt's own gates.
The feed is the ICMarkets demo account, so a pass is about those prices, not FundedNext's.

## 8. Notes added 2026-12-23
Added after the owner's review, before any trade was counted. The rule, costs, looks, z values and futility stops are unchanged. The
start moved from 23 to 24 December, so that no counted trade can be older than these notes. The lock was renewed.

**8.1 Number of rules tried.** Both counts in circulation are right, for different things:

| Count | What it is |
|---|---|
| 3,857 | rules the search generated with at least 300 signals |
| 3,844 | of those, the ones traded and ranked; 13 had fewer than 200 trades and were dropped |
| 3,854 | 3,844 plus 10 filters tried on the winner afterwards. This is the count used for this rule |
| 3,867 | 3,857 plus the 10 filters, the strictest count |

The original search's Deflated Sharpe is 0.20 with every one of them.

**8.2 Two Deflated Sharpe figures.** They measure different trades and neither reaches 0.95:

- **Original search DSR 0.20:** all 292 closed backtest trades, realistic fills, 3,854 rules.
- **Walk-forward harness DSR 0.42:** the honesty gate's run of this fixed rule on 236 of its trades (+0.328R), with that gate's own
  costs, 3,854 rules. It is still in-sample, because the rule was chosen on those candles.

The gap comes from the trades, not the costs: the gate tests from May 2024 and leaves out the first 56 trades, which lost on average.
This study's realistic fills on the same 236 trades give 0.41.

**8.3 The error formula.** The honesty gate reports a two-sided 95% interval that resamples whole weeks. That interval describes a
backtest. It never decides this test, even if the gate is run on these trades. The verdict uses only the formula and z values in
section 4, as the locked code computes them.

The formula treats trades as independent. That was checked on the 292 realistic trades by drawing whole weeks instead of single
trades, 100,000 times: the chance of a false pass is 4.1% by weeks and 4.3% by single trades. Trades in the same week were not
alike (correlation -0.03, about two trades a week). So the z values stay as registered. If live trades cluster more than these
did, the true false-pass chance would be higher.

**8.4 Expected result.** Repeating the whole search inside a walk-forward gave +0.024R (356 trades, 95% -0.115 to +0.160). That
measures the search method, not this rule, so it is not a direct estimate. It does make +0.239R optimistic, and with it the 81% in
section 6. At a true +0.024R the simulated outcomes are:

| SUPPORTED | STOPPED_FUTILE | NOT_SUPPORTED |
|---|---|---|
| 7% | 66% | 27% |

This assumes the looks are reached; too few trades by the end date gives INSUFFICIENT. A result other than SUPPORTED is the likeliest
ending. It would mean "not shown", not "proven zero". At +0.024R even a SUPPORTED result would be little more than luck, because a
rule with no edge passes 4% of the time.

## 9. Planned risk raised to $60 (2026-12-24)
The owner raised the planned risk per trade from $45 to $60 before any trade was counted. Lots are still rounded down, so with stops as wide
as in 2026 a trade really risks about $43 on average; at $45 it was about $27, and 14 of 86 signals were too small to open (7 at $60).

The rule, costs, looks, z values and futility stops are unchanged. **The verdict cannot change with this setting**, because it is measured
in R, which does not depend on size. The start moved from 24 to 26 December, so that no counted trade can be older than this note, and
the lock was renewed. A paper folder started under the earlier lock is not part of this test.
