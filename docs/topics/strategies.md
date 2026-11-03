# Topic: Strategies

> Created: 2026-10-21 · Updated: 2026-11-02 · Status: living

## In plain language
Strategies propose directional signals and their entry, stop and target prices.
Sizing and result validation use the selected account's stop budget from the existing
`AccountRules` authority. Selecting a different account does not bypass that budget.
The budget is all-in: on an instrument with a declared contract, the lot size covers the
stop distance plus the measured cost of a stop exit, and `sl_inr` includes that cost.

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
- **2026-11-01:** User rule reconfirmed: the stop budget includes fees and slippage.
  `BaseStrategy._get_lot_size` now adds `stop_round_trip_cost_per_unit` (XAUUSD 0.35 USD/oz)
  to the stop distance, as UltronRiskGate, the backtest journal and the live hook already did;
  `_calc_sl_inr` reports the all-in loss. A declared but incomplete cost block sizes to 0 lots
  (fail closed); no cost block keeps price-distance sizing. Legacy FX pip path unchanged.
- **2026-11-01 (BTCUSDT spot):** the user-confirmed BTCUSDT contract charges its fee as a share
  of notional (`commission_basis: FRACTION_OF_PRICE`). `_get_lot_size(sl_pips, price)` and
  `_calc_sl_inr` now price it at the entry close (S1–S10 pass `close`; the shared tail in
  `BaseStrategy` too), so sizing and the all-in loss check use the same fee. Without a price
  that fee cannot be priced and the strategy sizes 0 lots (fail closed). Per-unit blocks
  (XAUUSD) ignore the price: unchanged.
- **2026-11-02 (per-account limits):** an account entry may now carry its own stop share,
  minimum-profit share, investment share, tax rate and risk-gate limits
  (`core.position_sizing.active_account_view`). The active account is `C`, the FundedNext
  $6,000 free trial: strategies size to a $90 all-in stop (1.5% of capital). A and B unchanged.


- **2026-11-03 (FM semantic callers):** S15 passes its full configured trailing percentile window and causal index, retaining gap resets. The state resolver binds canonical sweep keys to current E01 identities and explicitly requires `retest_flag_e01` (FM-094); the supply adapter rejects unknown/historical semantic profiles and stale definition fingerprints. S16 consumes exact source-price packets with current FM/revision/hash, symbol/timeframe and same-observation admission; stale or altered packets are unavailable. Native quote spread requires an admitted terminal envelope, with decision-time expiry checked again. [Implementation and remaining evidence](../research/fm_equation_reuse_strategy_model_20261103/fm_implementation_results.md). The established-use inventory remains 197 used / 82 without established use; internal state dependencies count. Source history and model certification are separate.
