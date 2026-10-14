# Historical RR reach before the original SL

Scope: nine entry candidates appearing in the H8 selected-feature BASE books across accounts A/B and the original 1.5R/3R/5R comparison. These are individual opportunity measurements, including entries blocked in some books; no new portfolio income is claimed.

Data: the same admitted 2,300 M15 candles, July 6-August 7, 2026. Entries below belong to the scored July-August window. All times are broker calendar; intrabar event timestamps label the M15 OPEN, with observation available 15 minutes later.

Original entry and SL are retained. TP is disabled for the stop-only diagnostic. Every candle is inspected until the first original SL event or data cutoff. The favourable exit quote is bid for LONG and ask for SHORT.

RR reach is expressed on the same cost-inclusive ordinary-stop basis as the frozen grid. The existing ReviewedExecution.plan computes the RR at each price ceiling; no replacement sizing/target formula is introduced. The oracle confirms that the quoted peak target is reached before SL. The funding-inclusive column is the oracle net RR at that peak's first touch, not a claim that this is the globally funding-optimal exit.

| Entry | Side | Entry USD/oz | SL USD/oz | Favourable quote peak | Up to planned net RR | Net RR at peak incl. funding | Peak bar | Original SL bar / censor |
|---|---|---:|---:|---:|---:|---:|---|---|
| 07-20 16:00 | SHORT | 4008.09 | 4052.30 | 3998.42 | 0.214040R | 0.214040R | 07-20 17:15 | SL 07-21 08:15 |
| 07-21 16:00 | SHORT | 4053.89 | 4096.09 | 4044.65 | 0.214069R | 0.214069R | 07-21 16:45 | SL 07-22 03:15 |
| 07-22 16:00 | LONG | 4113.08 | 4095.56 | 4166.06 | 2.984652R | 2.984652R | 07-22 18:45 | SL 07-23 10:30 |
| 07-23 01:00 | SHORT | 4122.33 | 4177.35 | 3996.06 | 2.284852R | 2.328113R | 07-29 17:00 | SL 08-05 09:30 |
| 07-24 01:00 | LONG | 4046.66 | 4029.84 | 4051.03 | 0.247161R | 0.247161R | 07-24 03:45 | SL 07-24 05:45 |
| 07-27 16:00 | SHORT | 4083.68 | 4115.80 | 3996.06 | 2.708485R | 2.733134R | 07-29 17:00 | SL 07-29 22:00 |
| 07-28 16:00 | LONG | 4029.78 | 4007.50 | 4047.81 | 0.795546R | 0.769893R | 07-29 10:15 | SL 07-29 16:45 |
| 07-30 01:00 | LONG | 4069.20 | 3985.36 | 4371.78 | 3.599544R | 3.530995R | 08-07 15:45 | NO SL by 08-07 23:45; censored |
| 08-06 16:00 | SHORT | 4250.09 | 4296.53 | 4223.52 | 0.566456R | 0.566456R | 08-06 19:15 | SL 08-07 09:45 |

The July 22 LONG reaches 2.984652R, below its 3R target of 4166.331571 USD/oz. Its highest pre-stop bid is 4166.06. Thus a gross-price move near 3R does not establish a cost-inclusive 3R fill.

The July 27 SHORT reaches 2.708485R; the July 30 LONG reaches 3.599544R through the observed cutoff. After proxy funding, net RR at those peaks is 2.733134R and 3.530995R respectively. July 30 has no observed SL, so this is an observed-to-cutoff reach, not a final lifetime ceiling.

## Stop-candle ordering

The lower ceiling uses all non-stop candles and a safe opening quote on an intrabar stop candle. The potential upper also includes that stop candle's favourable extreme. A stop gap at OPEN excludes the rest of that candle. A larger upper is labelled ordering-unknown rather than counted as achieved before SL. For these nine entries both bounds coincide: no terminal-stop-candle extreme increases the measured ceiling.

## How to use the range

A positive target can be described as up to the recorded ceiling, under the same OHLC execution proxy. A retained 1.5R floor gives a historical interval from 1.5R to that ceiling only when the ceiling is at least 1.5R; the other five entries never reach that floor.

The endpoint is learned after entry. Exiting at the exact recorded peak would use hindsight. A tradable variable target still needs a pre-entry structural target, or a causal exit/trailing rule using only candles available at that time. This diagnostic changes no strategy, stop, target configuration or frozen future validation.

Verification: source/clock admission passed; 27 original candidate outcomes agree with the reach ceilings; the original artifact hashes are unchanged. Exact prices, source identity, costs, peak exits, stop-only paths and bounds are in [results.json](evidence/htf-reachable-rr-2026-10-14/results.json); the reproducible method is [method.txt](evidence/htf-reachable-rr-2026-10-14/method.txt).
