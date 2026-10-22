# Topic: Strategies

> Created: 2026-10-21 · Updated: 2026-10-21 · Status: living

## In plain language
Strategies propose directional signals and their entry, stop and target prices.
Sizing and result validation use the selected account's stop budget from the existing
`AccountRules` authority. Selecting a different account does not bypass that budget.

## Code covered
- [Strategy result](../../src/strategies/strategy_result.py) — `StrategyResult.validate` resolves the current selected-account budget.
- [Sizing helpers](../../src/strategies/base_strategy.py) — strategy sizing uses `AccountRules` at initialization.
- [Account authority](../../src/core/position_sizing.py) — `AccountRules.from_capital_management` and `max_sl_inr` own account risk calculation.

## Ins / Outs
- **Ins:** `capital_management.active_account`, declared account capital, investment and stop-risk fractions; proposed `sl_inr`.
- **Outs:** accepted validated result or a validation exception. Missing account declarations fail closed.

## Entry points & validations
- **Reached via:** individual strategy `compute` methods and callers validating strategy results.
- **Validated by:** selected-account boundary regression tests and strategy/sizing integration tests.

## Tests
- [Account-risk regression](../../tests/test_strategy_result_account_risk.py): A/B budget boundaries, current-account revalidation and missing-account rejection.
- [Sizing tests](../../tests/test_base_strategy_instrument_sizing.py).
- [Orchestrator tests](../../tests/test_strategy_orchestrator.py).

## Fits in architecture
Strategy results are proposals upstream of execution. This change reuses the existing
account authority without changing the [decision spine](../architecture/signal-flow.md)
or promoting a production configuration.

## Discussion (filled in-session)
- **2026-10-21:** Removed the fixed INR 25,000 validation ceiling. Account A's current
  configured budget is INR 30,000; Account B's is INR 3,000. Source/config changes in the
  shared tree prevent treating the fresh BTCUSDT rerun as a controlled historical delta.
