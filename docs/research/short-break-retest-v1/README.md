# Frozen SHORT break/retest research design v1

Strategy: **SBR-XAUUSD-M15-V1**. Experiment: **E-SBR-XAUUSD-M15-V1**. User requested freeze and preregistration on2026-10-13. Design is frozen; execution and validation are UNRUN. No trading source/configuration or active production pointer changes.

The [specification](specification.json) preserves the accepted conditional SHORT rule: completed H4 upper rejection, a closed M15 break below its frozen low, and a strictly later bearish retest failure. Enter next quote. Stop is the completed retest Bid high plus scenario spread plus0.2 closed-bar ATR. Target is fixed1.5 netRR; pre-entry closed reclaim cancels, post-entry closed reclaim exits next quote. Sessions remain analysis labels. No extra ATR floor, trailing, partial or future maximum target.

The JSON resolves operational equality and precedence before outcomes: equality at L is a reclaim; gaps greater than120minutes cancel unfilled orders; H4 refresh expires an unfilled candidate; complete parent inputs only; unrounded modeled research levels; no order may inspect fill-bar HLC. The source design and cost profile are SHA-bound. New implementation needs its own registered entry/target/exit semantics; existing SEM-039 is not silently reused.

## Fixed validation windows

| Purpose | Window, broker calendar | Treatment |
|---|---|---|
| Development | Sep28–Oct12 2026, plus prior context and observed Oct13 chart | Exposed; never counted as unseen evidence |
| Forward fold1 | Oct14 2026 00:00 to Nov16 00:00 exclusive | Reserved holdout; no tuning |
| Forward fold2 | Nov16 2026 00:00 to Jan1 2027 00:00 exclusive | Reserved holdout; no tuning |

No future candles have been fetched for this package. Use the approved DST-aware MT5 server clock; the validation crosses the US DST change, so constant UTC+3 is forbidden. Future data needs corpus hash/registry/range binding and a human-reviewed clock declaration before replay. Warm200 prior admitted M15 bars for context, with no warmup trades or candidates. Each fold starts with separate capital and no open positions. Administrative liquidation uses the first available OPEN quote at/after cutoff, within the fixed5-calendar-day grace, with market costs; if unavailable, mark unresolved and deny success. Previous-fold liquidation precedes any new-fold entry; no overlapping positions or fitted outcome information crosses folds.

## Comparisons and fixed costs

Two policies: the frozen rule and a matched control that removes only the retest-touch requirement. Same H4 context/break, reference, stop formula, target, risk, cancellation and exits. The control is the first later bearish close below L with sufficient body, even if its high does not reach L. It is an incremental comparator, not a replacement selected if it wins.

Three cost scenarios, all rerun through full eligibility and sizing rather than overlaid on selected trades:

| Scenario | Spread | Entry / protective / market-exit slip | Per-side fee | Full gross-to-net friction | Role |
|---|---:|---:|---:|---:|---|
| BASE |0.09|0.09 /0.09 /0.09|0.04|0.35|Primary |
| SPREAD_011 |0.11|0.09 /0.09 /0.09|0.04|0.37|Required robustness |
| JOINT_TAIL_PROXY |0.40|0.32 /0.32 /0.32|0.04|1.12|Diagnostic stress; not a measured joint quantile |

Three separate accounts: baseline INR100000,1% compounding risk; A INR1000000 with fixed INR30000 risk (30% allocation remains an assumption); B INR100000 with fixed INR3000 risk. Contract100, FX84, step/min0.01 and strategy max10lots. Eighteen fixed policy/cost/account cells per window; no parameter optimization or best-cell selection. Primary comparison is the baseline account; A/B report practical sizing and cash differences.

## Predeclared decision standard

The [validation plan](validation-plan.json) is authoritative. Minimum100 settled fills across30 entry days, with at least30 fills/10 entry days per fold, for primary and higher-spread SBR arms. This is a planning floor, not a guarantee of power or independence. Serial trades remain clustered by broker entry day; zero-trade days stay in the incremental comparison. Use10000 moving-block bootstrap replicates,5 trading-day blocks, seed20261013.

Research support requires positive one-sided95% lower bounds for BASE pooled netR expectancy and daily SBR-minus-control netR; positive BASE expectancy in each fold; positive pooled and each-fold expectancy at spread0.11; and positive expectancy without swap credits. Counts, data integrity, solvency, causal/cashflow fixtures and complete measurement-trust gates must also pass. Tail stress is fully reported but is not an alternative primary threshold.

Zero fills, too few days, unresolved outcomes, wide uncertainty or mixed folds mean INSUFFICIENT. Do not extend the period, remove sessions, alter stops/targets/costs or change direction to achieve a pass. HARMFUL requires trusted adequate data with an upper confidence bound below zero. The fixed tests make no power/Sharpe guarantee. Local deflated-Sharpe diagnostics must disclose18cells and unknown wider historical search history. A pass supports only the declared proxy-model research claim; it grants no live/G001/production authority.

## Integrity and implementation boundary

[freeze.json](freeze.json) pins byte hashes of the spec, plan, prereg contract and this README, plus source authorities. [validation-checks.json](validation-checks.json) records the package's schema/hash/algebra checks; these are not strategy performance or E-MT-00 evidence.

[measurement-contract.json](measurement-contract.json) validates against the repository v1.0.0 measurement schema, but is an immutable prereg snapshot, **not an E0 executable seal**. Code/source bindings, future data fingerprints, clean-path E-MT-00 and all27 E-MT-01 defect-class checks remain unrun. Its UNRUN/false trust fields are not edited later to pretend the prereg ran. A separate executable contract and result record must link these exact prereg hashes before holdout outcomes and preserve the frozen rules, costs, windows and metrics.

The source design, live screenshots, ATR comparison and earlier corpora are development inputs. No fresh outcome inspection was performed while producing this package. If implementation is ready after the holdout begins, it may use synthetic/exposed development data only and must preserve blindness. Exposed or invalid holdouts are disclosed; changed semantics require a new version and a newly preregistered future sample, never silent v1 edits. No scheduled job or automatic future run is created by this plan.

Package JSON/Markdown are explicitly UTF-8/LF through scoped .gitattributes entries, preventing automatic CRLF conversion from changing the frozen bytes on checkout. Recorded source-authority hashes retain the provenance of the source checkout; future executable bindings are separately sealed.
