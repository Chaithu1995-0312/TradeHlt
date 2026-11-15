# XAUUSD H4/H8 range and feature discovery - 2026-10-14

Exposed historical research only. Profitable examples were found; their feature ranges generated hypotheses. Selection and portfolio replay use the same sample, so positive results do not establish an edge. This study has no new executable measurement seal and does not authorize production.

## Declared design

The user requested profitable LONG examples and feature ranges, then directed signal formation to8h/4h with15min reserved for arithmetic. The common scored window is July16-August7,2026 broker calendar. Earlier July6-15history supplies ATR warmup; this was selected before outcomes because H8needs14TR/15complete parents. The admitted file contains2,300 M15 candles; SHA256 dcaf88a76b927d530924be4dc1f8dda4fcba431725099a8db4f1dfd806e8a78b. Existing human-reviewed MT5_SERVER_NY_DST clock and R3 corpus gate reused;24gap warnings retained.

H4 comes from ParentCandleBuilder with16exact M15 labels required. H8is two adjacent complete H4 candles, anchored00/08/16broker time, using canonical aggregation. H8is a research composition, not a new supported production calendar rule. Incomplete and unclosed trailing buckets are excluded. Source history has124complete H4/49complete H8 bars;81H4/30H8signal candles qualify inside the common window.

At each closed parent, both directions are independently labeled at the next executable M15 OPEN with delay<=120min. M15 HLC never forms entry signals. Higher-frame ATR14is the simple trailing TR mean over complete parents. LONG stop=signal low-0.2parentATR (Bid); SHORT stop=signal high+0.2parentATR+spread (Ask). Entry uses Ask+slip for LONG, Bid-slip for SHORT. Target is1.5 ordinary netR at admission, including modeled exit slippage and commissions; zero funding reserve is explicitly conditional. Stops and targets are frozen. M15 walks include the entry candle, OPEN triggers first and intrabar SL-first; no trailing, reclaim exit or invented terminal liquidation.

Previous adjacent complete same-frame high/low supplies the range context. Breakout: directional close outside previous range plus matching candle side. Sweep/reclaim: lower sweep/reclaim with bullish candle for LONG, upper sweep/reclaim with bearish candle for SHORT. Family gates require candle body>=fullfriction. All-direction controls retain both bullish and bearish signal candles.

Same account models: baseline INR100k/current-equity1% risk; A INR1M/INR100k allocation/INR30k fixed risk; B INR100k/INR10k allocation/INR3k fixed risk. A30% remains a comparison assumption. Allocation is not a modeled margin/notional cap. Costs BASE0.35USD/oz, SPREAD_0110.37, joint-tail1.12 are unchanged proxy scenarios; signed carry uses saved current funding proxies, not measured historical rates.

## Profitable candidate labels

These labels overlap, and cannot be summed into an account return. Unresolved candidates are retained separately. Counts below are BASE costs; candidate netR includes signed funding.

| Frame | Direction | Settled | Profitable | Losing | Unresolved |
|---|---|---:|---:|---:|---:|
| H4 | LONG | 79 | 33 | 46 | 2 |
| H4 | SHORT | 80 | 26 | 54 | 1 |
| H8 | LONG | 29 | 15 | 14 | 1 |
| H8 | SHORT | 29 | 4 | 25 | 1 |

## Recorded feature ranges

Every quantity is computed before entry using canonical candle/derived-math functions. Feature discovery uses only BASE labels. Full min/q10/q25/median/q75/q90/max values and censor counts are in [feature-ranges.json](evidence/htf-range-discovery-2026-10-14/feature-ranges.json). Table shows q10-median-q90; overlapping winner/loser ranges are not entry guarantees.

| Frame | Side | Outcome | Feature | q10 | Median | q90 |
|---|---|---|---|---:|---:|---:|
| H4 | LONG | WIN | body_ratio | 0.0898 | 0.3704 | 0.7941 |
| H4 | LONG | WIN | lower_wick_ratio | 0.0400 | 0.2428 | 0.5071 |
| H4 | LONG | WIN | upper_wick_ratio | 0.0668 | 0.2986 | 0.5605 |
| H4 | LONG | WIN | body_strength | 0.0698 | 0.4085 | 0.8193 |
| H4 | LONG | WIN | atr_abs | 28.7946 | 33.2786 | 42.0981 |
| H4 | LONG | WIN | momentum_atr | -0.6099 | 0.1609 | 1.1402 |
| H4 | LONG | LOSS | body_ratio | 0.1621 | 0.4621 | 0.7982 |
| H4 | LONG | LOSS | lower_wick_ratio | 0.0268 | 0.2566 | 0.4687 |
| H4 | LONG | LOSS | upper_wick_ratio | 0.0720 | 0.3160 | 0.4967 |
| H4 | LONG | LOSS | body_strength | 0.0945 | 0.3438 | 0.9232 |
| H4 | LONG | LOSS | atr_abs | 27.9136 | 33.1961 | 39.5889 |
| H4 | LONG | LOSS | momentum_atr | -0.6553 | -0.1614 | 0.9735 |
| H4 | SHORT | WIN | body_ratio | 0.1621 | 0.4115 | 0.7915 |
| H4 | SHORT | WIN | lower_wick_ratio | 0.0667 | 0.2724 | 0.5520 |
| H4 | SHORT | WIN | upper_wick_ratio | 0.0720 | 0.2875 | 0.4549 |
| H4 | SHORT | WIN | body_strength | 0.0945 | 0.3438 | 1.0774 |
| H4 | SHORT | WIN | atr_abs | 28.8986 | 32.8986 | 39.9300 |
| H4 | SHORT | WIN | momentum_atr | -0.6553 | 0.0886 | 1.1367 |
| H4 | SHORT | LOSS | body_ratio | 0.1234 | 0.4549 | 0.8035 |
| H4 | SHORT | LOSS | lower_wick_ratio | 0.0251 | 0.2372 | 0.4528 |
| H4 | SHORT | LOSS | upper_wick_ratio | 0.0700 | 0.3004 | 0.5640 |
| H4 | SHORT | LOSS | body_strength | 0.0703 | 0.4255 | 0.8938 |
| H4 | SHORT | LOSS | atr_abs | 27.9093 | 33.7400 | 40.6192 |
| H4 | SHORT | LOSS | momentum_atr | -0.6030 | -0.0012 | 0.8796 |
| H8 | LONG | WIN | body_ratio | 0.1238 | 0.3366 | 0.5896 |
| H8 | LONG | WIN | lower_wick_ratio | 0.0249 | 0.2162 | 0.4538 |
| H8 | LONG | WIN | upper_wick_ratio | 0.2371 | 0.4182 | 0.6229 |
| H8 | LONG | WIN | body_strength | 0.0932 | 0.2443 | 0.8458 |
| H8 | LONG | WIN | atr_abs | 49.8490 | 56.9707 | 59.8334 |
| H8 | LONG | WIN | momentum_atr | -0.1749 | 0.1527 | 0.9563 |
| H8 | LONG | LOSS | body_ratio | 0.1602 | 0.3951 | 0.8154 |
| H8 | LONG | LOSS | lower_wick_ratio | 0.0079 | 0.1016 | 0.3781 |
| H8 | LONG | LOSS | upper_wick_ratio | 0.1680 | 0.3235 | 0.6332 |
| H8 | LONG | LOSS | body_strength | 0.1115 | 0.2831 | 0.7144 |
| H8 | LONG | LOSS | atr_abs | 46.2254 | 51.0268 | 57.6989 |
| H8 | LONG | LOSS | momentum_atr | -1.1400 | -0.0748 | 0.5407 |
| H8 | SHORT | WIN | body_ratio | 0.2576 | 0.2930 | 0.5321 |
| H8 | SHORT | WIN | lower_wick_ratio | 0.0242 | 0.0774 | 0.2986 |
| H8 | SHORT | WIN | upper_wick_ratio | 0.3207 | 0.5020 | 0.6688 |
| H8 | SHORT | WIN | body_strength | 0.1412 | 0.2288 | 0.5505 |
| H8 | SHORT | WIN | atr_abs | 47.2416 | 50.4257 | 54.9978 |
| H8 | SHORT | WIN | momentum_atr | -0.0172 | 0.4727 | 0.6527 |
| H8 | SHORT | LOSS | body_ratio | 0.1165 | 0.3604 | 0.7605 |
| H8 | SHORT | LOSS | lower_wick_ratio | 0.0108 | 0.2048 | 0.4538 |
| H8 | SHORT | LOSS | upper_wick_ratio | 0.1710 | 0.3489 | 0.5952 |
| H8 | SHORT | LOSS | body_strength | 0.0836 | 0.2562 | 0.8458 |
| H8 | SHORT | LOSS | atr_abs | 48.3489 | 53.6264 | 59.8334 |
| H8 | SHORT | LOSS | momentum_atr | -1.0156 | 0.0547 | 0.8036 |

## Bounded hypothesis search

Before outcomes, fixed56univariate rules: per timeframe/direction, body_ratio cuts0.33/0.66, rejection-wick ratio0.2/0.5, body/ATR clipped strength0.5/1.0, momentum_atr0; both<= and>=. Minimum12settled labels for selection. Highest same-sample mean netR selected once; no repeated tuning or period extension. Censored labels excluded from fitting, retained in portfolio admission. These thresholds are discovered hypotheses, not independently validated settings.

| Frame | Side | Selected rule | Labels | Wins | Same-sample mean netR |
|---|---|---|---:|---:|---:|
| H4 | LONG | body_ratio >= 0.66 | 18 | 11 | 0.5181 |
| H4 | SHORT | body_strength <= 0.5 | 46 | 18 | -0.0352 |
| H8 | LONG | lower_wick_ratio >= 0.2 | 14 | 9 | 0.5964 |
| H8 | SHORT | body_ratio <= 0.33 | 13 | 3 | -0.4195 |

The H4 LONG hypothesis is body/range>=0.66. The H8 LONG hypothesis is lower-wick/range>=0.20. These rules do not automatically require a bullish candle: the exhaustive LONG universe deliberately includes bearish pullbacks as well. Adding candle-side or range-sweep conditions would be another hypothesis, not an unnoticed refinement.

No eligible SHORT feature rule has positive mean netR in the independent-candidate label universe: best H4is-0.0352R, best H8is-0.4195R. The paired SHORT rules were replayed as diagnostics. A positive combined book does not qualify these SHORT rules by itself.

## Complete sequential portfolio grid

Each cell has one position, refreshed risk sizing and its own capital. Opposite signals at the same quote are both skipped. Signals during a position or at its exit availability are skipped; fresh future signals may enter either direction, without forced alternation. Fixed families plus two direction controls yield72cells; the selected feature pairs yield18resubstitution cells. All90attempts are published. Net amounts in censored books include settled trades only, not an assumed final valuation.

| Frame | Costs | Arm | Account | Fills | Net INR, settled | No positive carry credits INR | Unresolved |
|---|---|---|---|---:|---:|---:|---|
| H4 | BASE | BREAKOUT_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H4 | BASE | BREAKOUT_BOTH | A | 12 | 84,332.82 | 82,594.66 | True |
| H4 | BASE | BREAKOUT_BOTH | B | 7 | 7,413.38 | 7,179.39 | False |
| H4 | BASE | SWEEP_RECLAIM_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H4 | BASE | SWEEP_RECLAIM_BOTH | A | 10 | -76,896.48 | -77,899.26 | False |
| H4 | BASE | SWEEP_RECLAIM_BOTH | B | 10 | -1,814.22 | -1,814.22 | False |
| H4 | BASE | ALL_LONG_CONTROL | baseline | 16 | -6,584.40 | -6,584.40 | False |
| H4 | BASE | ALL_LONG_CONTROL | A | 19 | 82,156.67 | 82,156.67 | True |
| H4 | BASE | ALL_LONG_CONTROL | B | 34 | -6,114.98 | -6,114.98 | False |
| H4 | BASE | ALL_SHORT_CONTROL | baseline | 8 | -600.97 | -600.97 | False |
| H4 | BASE | ALL_SHORT_CONTROL | A | 23 | -219,085.52 | -227,676.03 | True |
| H4 | BASE | ALL_SHORT_CONTROL | B | 33 | -25,405.80 | -26,341.73 | False |
| H4 | BASE | SELECTED_FEATURE | baseline | 13 | 1,489.36 | 1,489.36 | False |
| H4 | BASE | SELECTED_FEATURE | A | 28 | -40,206.45 | -47,660.47 | True |
| H4 | BASE | SELECTED_FEATURE | B | 31 | -1,024.37 | -1,726.32 | False |
| H4 | SPREAD_011 | BREAKOUT_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H4 | SPREAD_011 | BREAKOUT_BOTH | A | 12 | 84,374.82 | 82,636.66 | True |
| H4 | SPREAD_011 | BREAKOUT_BOTH | B | 7 | 7,418.42 | 7,184.43 | False |
| H4 | SPREAD_011 | SWEEP_RECLAIM_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H4 | SPREAD_011 | SWEEP_RECLAIM_BOTH | A | 10 | -76,935.12 | -77,937.90 | False |
| H4 | SPREAD_011 | SWEEP_RECLAIM_BOTH | B | 10 | -1,819.26 | -1,819.26 | False |
| H4 | SPREAD_011 | ALL_LONG_CONTROL | baseline | 16 | -6,542.78 | -6,542.78 | False |
| H4 | SPREAD_011 | ALL_LONG_CONTROL | A | 19 | 82,154.99 | 82,154.99 | True |
| H4 | SPREAD_011 | ALL_LONG_CONTROL | B | 34 | -6,122.92 | -6,122.92 | False |
| H4 | SPREAD_011 | ALL_SHORT_CONTROL | baseline | 8 | -601.81 | -601.81 | False |
| H4 | SPREAD_011 | ALL_SHORT_CONTROL | A | 23 | -219,356.84 | -227,947.35 | True |
| H4 | SPREAD_011 | ALL_SHORT_CONTROL | B | 33 | -25,440.24 | -26,376.17 | False |
| H4 | SPREAD_011 | SELECTED_FEATURE | baseline | 13 | 1,472.56 | 1,472.56 | False |
| H4 | SPREAD_011 | SELECTED_FEATURE | A | 28 | -40,236.79 | -47,690.81 | True |
| H4 | SPREAD_011 | SELECTED_FEATURE | B | 31 | -1,003.76 | -1,705.70 | False |
| H4 | JOINT_TAIL_PROXY | BREAKOUT_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H4 | JOINT_TAIL_PROXY | BREAKOUT_BOTH | A | 12 | 79,825.91 | 78,288.31 | True |
| H4 | JOINT_TAIL_PROXY | BREAKOUT_BOTH | B | 7 | 7,607.42 | 7,373.43 | False |
| H4 | JOINT_TAIL_PROXY | SWEEP_RECLAIM_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H4 | JOINT_TAIL_PROXY | SWEEP_RECLAIM_BOTH | A | 10 | -68,926.22 | -69,761.88 | False |
| H4 | JOINT_TAIL_PROXY | SWEEP_RECLAIM_BOTH | B | 10 | -473.16 | -473.16 | False |
| H4 | JOINT_TAIL_PROXY | ALL_LONG_CONTROL | baseline | 14 | -6,866.53 | -6,866.53 | False |
| H4 | JOINT_TAIL_PROXY | ALL_LONG_CONTROL | A | 19 | 83,996.70 | 83,996.70 | True |
| H4 | JOINT_TAIL_PROXY | ALL_LONG_CONTROL | B | 33 | -5,977.63 | -5,977.63 | False |
| H4 | JOINT_TAIL_PROXY | ALL_SHORT_CONTROL | baseline | 6 | -431.44 | -431.44 | False |
| H4 | JOINT_TAIL_PROXY | ALL_SHORT_CONTROL | A | 23 | -220,265.45 | -228,688.84 | True |
| H4 | JOINT_TAIL_PROXY | ALL_SHORT_CONTROL | B | 33 | -25,074.82 | -25,977.32 | False |
| H4 | JOINT_TAIL_PROXY | SELECTED_FEATURE | baseline | 10 | 346.39 | 346.39 | False |
| H4 | JOINT_TAIL_PROXY | SELECTED_FEATURE | A | 27 | -149,093.73 | -156,246.92 | True |
| H4 | JOINT_TAIL_PROXY | SELECTED_FEATURE | B | 30 | -13,233.13 | -13,935.08 | False |
| H8 | BASE | BREAKOUT_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H8 | BASE | BREAKOUT_BOTH | A | 5 | 68,362.04 | 67,760.37 | False |
| H8 | BASE | BREAKOUT_BOTH | B | 2 | 395.05 | 395.05 | False |
| H8 | BASE | SWEEP_RECLAIM_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H8 | BASE | SWEEP_RECLAIM_BOTH | A | 2 | 85,327.49 | 85,327.49 | False |
| H8 | BASE | SWEEP_RECLAIM_BOTH | B | 0 | 0.00 | 0.00 | False |
| H8 | BASE | ALL_LONG_CONTROL | baseline | 1 | -942.35 | -942.35 | False |
| H8 | BASE | ALL_LONG_CONTROL | A | 14 | 90,833.68 | 90,833.68 | True |
| H8 | BASE | ALL_LONG_CONTROL | B | 16 | -1,080.92 | -1,080.92 | False |
| H8 | BASE | ALL_SHORT_CONTROL | baseline | 0 | 0.00 | 0.00 | False |
| H8 | BASE | ALL_SHORT_CONTROL | A | 11 | -167,197.16 | -170,640.05 | True |
| H8 | BASE | ALL_SHORT_CONTROL | B | 11 | -15,911.77 | -16,012.04 | True |
| H8 | BASE | SELECTED_FEATURE | baseline | 0 | 0.00 | 0.00 | False |
| H8 | BASE | SELECTED_FEATURE | A | 8 | 58,865.80 | 57,528.76 | False |
| H8 | BASE | SELECTED_FEATURE | B | 4 | 3,771.49 | 3,738.07 | False |
| H8 | SPREAD_011 | BREAKOUT_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H8 | SPREAD_011 | BREAKOUT_BOTH | A | 5 | 68,388.92 | 67,787.25 | False |
| H8 | SPREAD_011 | BREAKOUT_BOTH | B | 2 | 395.89 | 395.89 | False |
| H8 | SPREAD_011 | SWEEP_RECLAIM_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H8 | SPREAD_011 | SWEEP_RECLAIM_BOTH | A | 2 | 85,355.21 | 85,355.21 | False |
| H8 | SPREAD_011 | SWEEP_RECLAIM_BOTH | B | 0 | 0.00 | 0.00 | False |
| H8 | SPREAD_011 | ALL_LONG_CONTROL | baseline | 1 | -944.03 | -944.03 | False |
| H8 | SPREAD_011 | ALL_LONG_CONTROL | A | 14 | 89,741.99 | 89,741.99 | True |
| H8 | SPREAD_011 | ALL_LONG_CONTROL | B | 16 | -1,091.00 | -1,091.00 | False |
| H8 | SPREAD_011 | ALL_SHORT_CONTROL | baseline | 0 | 0.00 | 0.00 | False |
| H8 | SPREAD_011 | ALL_SHORT_CONTROL | A | 11 | -167,295.44 | -170,738.33 | True |
| H8 | SPREAD_011 | ALL_SHORT_CONTROL | B | 11 | -15,923.53 | -16,023.80 | True |
| H8 | SPREAD_011 | SELECTED_FEATURE | baseline | 0 | 0.00 | 0.00 | False |
| H8 | SPREAD_011 | SELECTED_FEATURE | A | 8 | 58,905.28 | 57,568.24 | False |
| H8 | SPREAD_011 | SELECTED_FEATURE | B | 4 | 3,774.01 | 3,740.59 | False |
| H8 | JOINT_TAIL_PROXY | BREAKOUT_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H8 | JOINT_TAIL_PROXY | BREAKOUT_BOTH | A | 5 | 69,396.92 | 68,795.25 | False |
| H8 | JOINT_TAIL_PROXY | BREAKOUT_BOTH | B | 2 | 427.39 | 427.39 | False |
| H8 | JOINT_TAIL_PROXY | SWEEP_RECLAIM_BOTH | baseline | 0 | 0.00 | 0.00 | False |
| H8 | JOINT_TAIL_PROXY | SWEEP_RECLAIM_BOTH | A | 2 | 86,394.71 | 86,394.71 | False |
| H8 | JOINT_TAIL_PROXY | SWEEP_RECLAIM_BOTH | B | 0 | 0.00 | 0.00 | False |
| H8 | JOINT_TAIL_PROXY | ALL_LONG_CONTROL | baseline | 0 | 0.00 | 0.00 | False |
| H8 | JOINT_TAIL_PROXY | ALL_LONG_CONTROL | A | 14 | 93,796.59 | 93,796.59 | True |
| H8 | JOINT_TAIL_PROXY | ALL_LONG_CONTROL | B | 16 | -6,108.10 | -6,108.10 | False |
| H8 | JOINT_TAIL_PROXY | ALL_SHORT_CONTROL | baseline | 0 | 0.00 | 0.00 | False |
| H8 | JOINT_TAIL_PROXY | ALL_SHORT_CONTROL | A | 11 | -170,555.42 | -173,931.46 | True |
| H8 | JOINT_TAIL_PROXY | ALL_SHORT_CONTROL | B | 11 | -14,390.36 | -14,457.22 | True |
| H8 | JOINT_TAIL_PROXY | SELECTED_FEATURE | baseline | 0 | 0.00 | 0.00 | False |
| H8 | JOINT_TAIL_PROXY | SELECTED_FEATURE | A | 8 | 57,620.20 | 56,350.01 | False |
| H8 | JOINT_TAIL_PROXY | SELECTED_FEATURE | B | 4 | 1,542.07 | 1,508.64 | False |

## Selected H8 sequence and account differences

BASE selected-feature Account A:8settled fills, net INR58,865.80;3LONG legs net INR56,757.64 and5SHORT legs net INR2,108.16. Account B:4settled fills, net INR3,771.49;3LONG legs net INR-330.15 and1SHORT leg net INR4,101.64. Thus B combined profit is not evidence that its LONG branch alone is profitable. Different lot feasibility changes which positions occupy the book, and therefore later signal availability.

Without positive swap credits the H8selected books remain positive: A INR57,528.76, B INR3,738.07. Under SPREAD_011 A/B net INR58,905.28/3,774.01; joint-tail A/B net INR57,620.20/1,542.07. This is same-sample sensitivity, not a robustness certificate. Baseline takes0H8selected trades because legal minimum lots exceed its1% risk on these candidates.

BASE H8breakout family has5settled A fills/net INR68,362.04 and2Bfills/net INR395.05. H8sweep/reclaim A has2settled LONG wins/net INR85,327.49; B has0fills. These small counts cannot select a final family.

Example profitable H8LONG, Account B: signal July22 08:00-16:00, entry July22 16:00 at4113.08, stop4095.55614, target4139.79079. Exit16:30candle at4139.70079 after modeled slippage,0.02lots, net INR4,458.852. Entry uses no current M15 high/low/close.

The selected H8A LONG entered July30 01:00 and exited August5 15:00. Negative funding reduces its net target outcome to1.45887R. Ordinary target1.5R is not an overnight funding guarantee when reserve=0.

## Risk, validation and limits

75existing focused canonical tests passed (parent aggregation/calendar/candle/derived arithmetic/reviewed execution). Eight prefix probes preserve parent values and pre-entry features without future data. Five explicit LONG/SHORT fixtures cover SL-first ambiguity, adverse stop gaps and opening TP before later intrabar stop. Saved declaration/method hashes rechecked; independent943portfolio-trade cash/chronology/ordinary-sizing checks passed.

There are3ambiguous candidate-label instances across cost scenarios; conservative SL-first labeling retained. Candidate labels are not independent observations. There are29repeated portfolio-trade instances where actual losses exceed the ordinary loss budget:20have negative funding and9have other/gap effects. These are repeated across arms/scenarios, not29independent market events. The selected H8books have0such budget overruns. Ordinary lot-sizing correctness does not guarantee a gap/funding cap.

Actual July/August spread, fills, funding and tick order are unknown. The first research attempt failed before outcome output because a canonical target identity was missing; the adapter supplied terminal fixed_r target identity without changing economic parameters. That attempt is retained in validation evidence. Original SBR source seal still passes; it does not certify this new study. Original SBR specification, forward dates and result files are unchanged.

## Proposed next hypothesis, not yet frozen

Use the H8 lower-wick>=0.20 LONG rule as a candidate for a separately preregistered test, with completed-candle availability, the declared structural stop and cost-inclusive target. Its SHORT counterpart remains unqualified; do not force alternation. Before any validation claim, resolve overnight funding reserve/maximum holding treatment, actual margin-cap requirements, ambiguity treatment and a new untouched validation period. Keep all56searched rules and90portfolio cells in the selection history. No current-historical profit is proof of a future edge.

Raw [results](evidence/htf-range-discovery-2026-10-14/results.json), [validation](evidence/htf-range-discovery-2026-10-14/validation.json), [pre-outcome declaration](evidence/htf-range-discovery-2026-10-14/declaration.json), and reproducible [research method](evidence/htf-range-discovery-2026-10-14/method.txt).
