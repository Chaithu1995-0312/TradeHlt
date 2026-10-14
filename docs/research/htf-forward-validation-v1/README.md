# Untouched HTF validation declaration

This is a future preregistration, not a backtest result or a scheduled task.

| Item | Frozen choice |
|---|---|
| Instrument | XAUUSD |
| Entry window, broker calendar | January 7 through March 31, 2027 |
| Warmup | December 7, 2026 through January 6, 2027; features only |
| Exit follow-up | April 2027, existing positions only |
| Final cutoff | May 1, 2027 exclusive |
| Decisions / execution | H4 and H8 / M15 |
| RR | 1.5, 3 and 5 ordinary net R |
| Matrix | All 270 existing account/cost/arm/frame/RR books |
| Current result | NOT_RUN; future data and forward runner not admitted |

## Why this period?

The SBR declaration already reserves October 14 through December 31, 2026, with its final exit grace ending January 6, 2027 exclusive. This new scored period starts afterward. July-August and the inspected October material are exposed development data and cannot become a fresh holdout.

Warmup may use preceding market dates only after the earlier SBR grace cutoff; it contributes no trades, fitting or P&L to this validation. A setup must itself close and become available on or after January 7. Books start flat and retain capital/position continuity across the three fixed January/February/March reporting blocks.

April is a fixed observation tail declared now, not an outcome-driven extension. No April entries or tuning. Existing positions retain the inherited SL/TP and modeled costs; no forced liquidation. Any position still open at May 1 remains unresolved, and its cell cannot receive a positive validation verdict.

## What stays fixed?

The package copies the prior HTF strategy and oracle basis: causal next-M15-OPEN entry; signal extreme plus 0.2 parent ATR stop; Bid/Ask handling; all three cost cases, all three accounts, five arms and the same selected-feature cuts. Targets, session treatment, account sizing and signed funding proxies do not change. No winner from the exposed 270-book maximum is carried forward as a chosen strategy.

Source/data/clock admission is still mandatory. The historical 666-input binding cannot admit a future corpus. A separate period-specific runner, committed source/input binding and measurement-trust seal must be built and tested using only synthetic or exposed development data before holdout outcomes. No file/hash or clock approval is fabricated here; a constant UTC+3 must not be assumed across the whole future period.

## What would count as positive validation?

The primary assessment covers all 30 fixed strategy cells in Account B under BASE costs. Account B is anchored to the user-specified INR100,000 capital, INR10,000 allocation and INR3,000 risk policy; A remains a comparison assumption and baseline1% remains a reference. All 270 books are still reported.

Each assessed cell needs at least 30 settled fills on 20 entry days, at least five fills and five entry days in each fixed reporting block, and complete settlement. These are planning floors, not guaranteed statistical power. No date extension for low counts.

Positive conditional research support requires the predeclared net-return bound, positive pooled INR, positive results in all blocks and SPREAD_011, positive results after removing carry credits, and clean measurement/risk/accounting gates. Any realized loss above the ordinary Account B risk budget fails the risk gate. This does not turn that budget into a guaranteed market loss cap.

The 30 primary claims use a nominal Bonferroni allocation of 0.05/30 to each one-sided test. This follows the general multiple-comparison bound in [NIST's Bonferroni method](https://itl.nist.gov/div898/handbook/prc/section4/prc473.htm). Individual moving-block bootstrap bounds remain approximate; this correction does not prove their finite-sample coverage or power. Exact resampling, seed and gates are in validation-plan.json.

No claim is permitted without its executable measurement seal. No automatic best-RR selection, deployment, session filter or later rule refinement follows from a positive cell. Any refinement needs a later independent declaration.

## Frozen files and status

[specification.json](specification.json) binds the inherited rules, dates and future-admission requirements. [validation-plan.json](validation-plan.json) fixes the primary population, uncertainty calculation and final verdicts. [freeze.json](freeze.json) pins their bytes and this README; verification evidence is in [validation-checks.json](validation-checks.json).

Existing HTF/SBR freezes remain untouched. Future candles were not fetched or read for this declaration. No watcher, reminder or automation was created.
