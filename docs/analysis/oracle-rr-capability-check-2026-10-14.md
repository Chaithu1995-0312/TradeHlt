# Existing RR oracle capability check - 2026-10-14

Verified from current source. The repository already contains both static RR arithmetic checks and forward outcome/exit-comparison oracles. The H4/H8 discovery study used fixed1.5ordinary netRR via canonical ReviewedExecution; it did not use an oracle to choose a best RR.

| Capability | Source | What it computes |
|---|---|---|
| Planned gross reward/risk | src/analytics/metrics_oracle.py:244 | abs(TP-entry)/abs(entry-SL); no costs, no direction-geometry validation |
| Independent ledger metrics | src/analytics/metrics_oracle.py:179 | Win rate, PF, mean R, capital drawdown and related metrics |
| LONG/SHORT exit outcomes | src/research/oracle/multi_tp_walk.py:143 | Gross position-weighted R for supplied entry/SL/TP1/TP2 and future bars |
| Independent twin | src/research/oracle/reference_walker.py:168 | Same exit object derived as two independent legs for triangulation |
| Dense per-bar net labels | src/research/oracle/labeler.py:155 | Both directions, declared SL variants/tie-breaks, gross R minus component cost R |
| Exit comparison | src/research/oracle/exit_sweep.py:74 | Same candidate population under specified geometry and stop policies |
| Counterfactual ceilings | src/research/oracle/exit_analysis.py:188 | Distinguishes perfect-information MFE from policy-grid causal comparison |

The multi-target kernel accepts caller-provided targets, so a declared5R target can be evaluated. The supplied target is not an oracle prediction or automatic optimal-RR calculation. The exit sweep accepts a caller's tp2 multiplier; its grid does not independently infer an economically correct5R.

## Compatibility with the recorded HTF experiment

| Axis | Standard oracle labeler/kernel | Current H4/H8 study |
|---|---|---|
| Signal and entry | labeler entry=matrix close (labeler.py:228) | Closed H4/H8 signal, next M15 Bid/Ask OPEN with entry slippage |
| First walked candle | future begins p+1; kernel requires index>entry_index | Actual entry candle included after OPEN fill |
| Targets | TP1/TP2, default50%partial | Single terminal target, no partial |
| Stop management | default half-way post-TP1 trail | Fixed stop throughout |
| OPEN vs intrabar conventions | Declared whole-bar SL-first/optimistic/observable ordering; adverse stop-gap helper | Opening quote SL/TP first, then intrabar SL-first |
| Target cost | ComponentCostModel target exit treated as limit: no extra market-exit slippage | Target closure pays modeled market-exit slippage0.09BASE |
| Funding | labeler uses stamped-date nights; cost model charges debits and excludes positive credits | Signed funding, broker-midnight proxy, Wednesday triple |
| R denominator | Raw entry-to-stop price distance | Planned ordinary loss including stop slippage and round-trip fees |
| Horizon/end | max_forward default40, declared timeout marking; labeler omits insufficient-tail units | Fixed corpus end; open positions explicitly unresolved |
| Study population | Dense overlapping per-bar labels | HTF candidate labels plus separate single-position portfolio books |

These are measurement-basis differences, not a claim that one module is broken. An adapter must preserve the signal and quote availability clock and include the entry candle without lying about entry_index. It must also specify target/stop/gap policy, cost placement, funding and the denominator before numerical comparisons.

With50%at1.5R and50%at5R, a fully successful two-leg trade earns0.5*1.5+0.5*5=3.25grossR, before costs. A clean single-target5R comparison must explicitly disable the partial and trail rather than only increasing TP2. Default tp2_mult in label_corpus is2.0; CLI resolves the production-config value. The name tp2_atr_multiplier is used as an R multiplier in this path (labeler.py:263), not absolute ATR.

Perfect-information MFE and best future RR are labels for research. They are not targets known at entry. The existing scan supports overlap-aware block resampling, chronological purge/embargo and direction-matched controls; an already-exposed historical sample cannot become untouched validation by re-splitting it.

## Checks performed

- 45passed: tests/research/test_multi_tp_walk_parity.py, tests/research/test_oracle_labeler.py, tests/analytics/test_metrics_oracle_parity.py::test_oracle_is_independent_of_production_path.
- Independently rechecked all90 saved HTF portfolio books with metrics_oracle: realized capital drawdown, win rate and mean netR match. Empty books kept as empty, not interpreted as zero expectancy evidence.
- H8selected-feature BASE Account A:8trades, win rate0.5, mean netR0.2474561088, PF in R1.4950660791, realized DD0.05776367808.
- Account B:4trades, win rate0.5, mean netR0.2466680125, PF in R1.4870884912, realized DD0.02732965130.
- Example LONG gross planned RR1.5242526515 differs from prescribed1.5 ordinary netRR because the latter includes execution costs. This is an expected basis difference.
- These checks do not validate an optimal target, current-candidate causal edge or production readiness.

No source, target, frozen declaration or portfolio output changed. Next research step is a declared1.5/3/5RR comparison under an aligned quote/cost/exit basis, retaining LONG and SHORT, all accounts, rejected orders and unresolved positions.
