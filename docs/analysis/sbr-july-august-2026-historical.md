# XAUUSD July-August 2026 historical replay

Completed historical diagnostic with unchanged frozen SBR v1 rules. This is exposed history selected by the user after inventory, not an out-of-sample forward validation. No formal SUPPORTED/HARMFUL adjudication is made.

## Declared period and admission

- Corpus: data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv; SHA256 dcaf88a76b927d530924be4dc1f8dda4fcba431725099a8db4f1dfd806e8a78b.
- 2,300 rows: July6 01:00 through August7 23:45 broker time. First200 warmup; 2,100 scored July8 05:00 through August7.
- Dataset ID XAUUSD_MT5_TVWINDOW_20260706_20260807; bound, no path rewrite, matching hash and previously human-reviewed MT5_SERVER_NY_DST clock.
- Canonical admission WARN:24 intra-session gap warnings, no hard failures. The loader and canonical gate were used; admission is not an economic certification.
- Scoring ends August8 00:00; five-day grace declared, but no post-cutoff quotes exist. No liquidation price invented. All actual positions settled before cutoff.
- Strategy/spec/forward declaration hashes unchanged. Existing measurement seal verified before and after the run.
- Every cell reruns eligibility, sizing and lifecycle; sessions are analysis-only. Frozen SHORT logic, net target1.5R, structural retest-high + spread +0.2ATR stop.

## Accounts and cost assumptions

Baseline: INR100,000 capital,1% current-equity ordinary risk. A: INR1,000,000 capital, INR100,000 allocation, INR30,000 fixed risk. B: INR100,000 capital, INR10,000 allocation, INR3,000 fixed risk. A/B30% allocation risk are the declared comparison assumptions.

BASE: spread0.09, entry/exit slippage0.09, round-trip commission0.08 USD/oz; full friction0.35. SPREAD_011 changes spread to0.11 (full0.37). JOINT_TAIL_PROXY uses spread0.40 and slippage0.32 (full1.12); diagnostic assumptions, not measured historical realizations. Spread/slippage are already in execution prices; commissions/carry are separately booked once.

## Complete comparison grid

| Arm | Costs | Account | Fills | Net INR | Mean net R | Win rate | Realized max drawdown |
|---|---|---|---:|---:|---:|---:|---:|
| SBR | BASE | baseline | 6 | -2,220.05 | -0.4840 | 16.67% | 2.69% |
| SBR | BASE | A | 7 | -114,868.18 | -0.5577 | 14.29% | 12.94% |
| SBR | BASE | B | 7 | -9,754.99 | -0.5577 | 14.29% | 11.16% |
| SBR | SPREAD_011 | baseline | 6 | -2,225.93 | -0.4843 | 16.67% | 2.69% |
| SBR | SPREAD_011 | A | 7 | -114,459.10 | -0.5579 | 14.29% | 12.91% |
| SBR | SPREAD_011 | B | 7 | -9,779.35 | -0.5579 | 14.29% | 11.19% |
| SBR | JOINT_TAIL_PROXY | baseline | 3 | 27.34 | -0.0650 | 33.33% | 0.81% |
| SBR | JOINT_TAIL_PROXY | A | 5 | -57,183.48 | -0.3906 | 20.00% | 7.26% |
| SBR | JOINT_TAIL_PROXY | B | 5 | -4,111.25 | -0.3906 | 20.00% | 5.61% |
| NO_TOUCH_CONTROL | BASE | baseline | 9 | -2,422.03 | -0.3782 | 22.22% | 4.18% |
| NO_TOUCH_CONTROL | BASE | A | 11 | -159,655.92 | -0.4913 | 18.18% | 18.92% |
| NO_TOUCH_CONTROL | BASE | B | 11 | -13,453.72 | -0.4913 | 18.18% | 16.75% |
| NO_TOUCH_CONTROL | SPREAD_011 | baseline | 9 | -2,426.23 | -0.3784 | 22.22% | 4.20% |
| NO_TOUCH_CONTROL | SPREAD_011 | A | 11 | -157,820.22 | -0.4914 | 18.18% | 18.85% |
| NO_TOUCH_CONTROL | SPREAD_011 | B | 11 | -13,480.60 | -0.4914 | 18.18% | 16.81% |
| NO_TOUCH_CONTROL | JOINT_TAIL_PROXY | baseline | 6 | -2,367.67 | -0.5325 | 16.67% | 2.37% |
| NO_TOUCH_CONTROL | JOINT_TAIL_PROXY | A | 8 | -145,991.59 | -0.6191 | 12.50% | 14.60% |
| NO_TOUCH_CONTROL | JOINT_TAIL_PROXY | B | 8 | -12,450.43 | -0.6191 | 12.50% | 12.45% |

## BASE baseline entry / SL / TP / exit trace

All trades SHORT. Prices USD/oz. Entry includes entry slippage; SL/TP are Ask trigger levels; exit includes exit slippage. Times below are broker time, not IST; intrabar exit labels identify candles, not exact tick times.

| Entry time | Entry | Frozen SL | Frozen TP | Exit fill | Exit reason | Lots | Net INR |
|---|---:|---:|---:|---:|---|---:|---:|
| 2026-07-08T14:30:00 | 4050.14000 | 4057.28371 | 4038.99943 | 4057.37371 | SL_HIT | 0.01 | -614.35 |
| 2026-07-16T17:15:00 | 3989.00000 | 4000.38586 | 3971.49621 | 4000.47586 | SL_HIT | 0.01 | -970.69 |
| 2026-07-16T19:30:00 | 3987.45000 | 3994.61114 | 3976.28329 | 3992.23000 | THESIS_RECLAIM | 0.01 | -408.24 |
| 2026-07-20T17:15:00 | 3998.73000 | 4009.71729 | 3981.82407 | 4006.92000 | THESIS_RECLAIM | 0.01 | -694.68 |
| 2026-08-03T15:45:00 | 4044.93000 | 4054.47000 | 4030.19500 | 4030.28500 | TP_HIT | 0.01 | 1,223.46 |
| 2026-08-05T02:30:00 | 4067.14000 | 4075.96457 | 4053.47814 | 4076.05457 | SL_HIT | 0.01 | -755.54 |

## Interpretation and validation

BASE baseline:13 candidates,7 orders,6fills; one order rejected below minimum legal lot. Three SL exits, two thesis-reclaim exits and one TP. A/B fill the seventh order because their larger risk budgets permit legal sizing;4SL,2reclaim,1TP.

BASE losses occur before separately booked commission as well: baseline execution-price gross INR-2,179.73, commission INR40.32, carry0, net INR-2,220.05. Gross here already contains spread/slippage in fills; it is not a friction-free strategy comparison. Zero carry means zero-swap sensitivity is identical in this sample.

NO_TOUCH_CONTROL BASE baseline takes9trades, net INR-2,422.03, mean net R-0.3782 versus SBR6trades/net INR-2,220.05/mean net R-0.4840. Fewer trades and a smaller cash loss do not establish that touch improves expectancy.

Stress baseline SBR has3fills and net INR+27.34 but mean net R-0.0650. Costs change admission/lot sizes, so this is a different executed population, not evidence that higher costs improve a strategy. No scenario is selected after outcomes.

All18 cells complete, no unresolved/unfilled end-state positions, no insolvency, no gap-budget overruns. Independent cashflow/ordinary-risk/causal-entry audits pass for every saved run. Both baseline BASE arm repeats are byte-fingerprint identical. All20 saved result fingerprints rederived successfully.

Existing measurement seal remains PASS,27 mutation classes COMPLETE, forward_result UNTESTED and economic_claims_allowed false. Only6 primary fills across5entry days; far below the frozen100fill/30day floor, and this historical experiment does not have the two declared forward folds. No reliable edge or harmful-strategy inference.

Raw evidence and pre-outcome declaration: [evidence folder](evidence/sbr-july-august-2026-historical/). Source participation is the custom SBR research runner; CRT engine/resolver/fusion/Ultron/live rail are outside this replay. Production is unchanged.
