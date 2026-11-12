# H4 parent CRT to M15 trade equation

Recorded 2026-11-13. Baseline observed in the checkout is the version selected by [ACTIVE_VERSION](../../configs/production/ACTIVE_VERSION), v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11. Use each run's saved configuration for historical comparisons. The wider walk is documented in [Target State Equation](target_state_equation.md).

## Flow and variables

| Stage | Equation or decision | Evidence to retain |
|---|---|---|
| H4 parent | C1 sets a range. C2 sweeps an edge. C3 confirms bias bP in {-1, +1}. Outside C3 the bias is 0. At M15 approval, allow bP = 0 or bP = d. | Parent candle identity, bias and availability timestamp |
| M15 sweep | A single low sweep gives d = +1 and wick s = low. A single high sweep gives d = -1 and wick s = high. A dual sweep produces no M15 sweep event. | Setup identity, direction, sweep candle, wick and range identity |
| Displacement | A body in direction d and a close beyond s in direction d must also pass the engine's body size, body ratio, candle range and age checks. Retain displacement close D. | Displacement candle and ATR at that check |
| Expansion | A candle in direction d must close beyond D. With positive ATR, d * (C - D) must meet the configured minimum in ATR units. | Expansion observation and its ATR |
| Reset geometry | M = abs(D - s). For M > 0 the adverse retracement is d * (D - C) / M and the extension is d * (C - s) / M. Apply the registered reset policy with its state and clock guards. | Sweep wick and displacement close shared across both checks |
| Swept-edge retest | At retest r, use e = l_r for long or h_r for short. Depth = d * (C_r - e). The active band is 0.1 * ATR_r through max(0.15 * (h_r - l_r), 0.3 * ATR_r), with the separate displacement-strength check. | Retest bar, active range, ATR and cached features |
| Approval | Apply engine confirmation and decision gates. At approval a, E = C_a. With m = (h_a + l_a) / 2, the range position condition is d * (E - m) <= 0. Apply the recorded H4 bias available at a. | Decision bar and result, approval range, approval ATR and H4 evidence |
| Trade plan | SL = s - d * (0.2 * ATR_a). R = d * (E - SL). Reject R <= 0. TP1 = E + d * k1 * R. TP2 = E + d * 2 * R. | Initial entry, stop, risk distance, targets and intent |

The active TP1 multiples k1 are 0.8 for pullback, 1.0 for reversal, 1.2 for liquidity sweep and 1.5 for breakout. The legacy config key names say ATR, while the target calculation uses initial R. Account admission, fills and outcomes are downstream of price construction.

## Reuse and policy boundaries

- Carry one setup identity and the same M15 direction, sweep wick and displacement close. Reuse the initial risk distance for both targets.
- Preserve the range identity and absolute ATR observation used at each check. A refreshed range and an ATR measured on a later bar are new observations. The retest edge and the sweep wick have separate roles.
- Reuse the registered sweep and impulse predicates. Keep the observed policy distinction explicit. H4 selects the high sweep first on a dual sweep, while the M15 detector refuses a dual sweep.
- Retain H4 objective as recorded context. The baseline disables its objective gate and uses a fixed-R TP2. H4-objective targeting or a changed dual-sweep policy would require their own backtest arms.
- A parity implementation can compose existing authorities and carry setup identity. Compare the registered candidate to a pinned baseline on the same source, candle corpus, run window and account. Compare setup decisions and E, SL, TP1 and TP2 before comparing aggregate results.

## Source authorities

- [Parent state and sweep selection](../../src/config_layer/parent_crt.py) and [shared geometry predicates](../../src/structure/predicates.py)
- [M15 displacement checks](../../src/config_layer/crt_transition_ops.py), [expansion geometry](../../src/config_layer/expansion_geometry.py), [retest geometry](../../src/config_layer/retest_geometry.py) and [reset geometry](../../src/config_layer/reset_geometry.py)
- [Engine approval, stop and target builders](../../src/config_layer/crt_engine_v2.py)
- [Trading concept contracts](../../configs/formulas/concept_contracts.yaml) and [observed baseline configuration](../../configs/production/v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11.json)

## Candidate implementation

Candidate version: `v2_htfcrt_parent_to_trade_equation_2026_11`. Baseline source commit: `bd8e62be807487b6683bf44d4f63cac16e307d74`. The candidate inherits the baseline parameters and account policy and is registered for explicit selection.

The engine uses one stop buffer calculation for either stop anchor and passes the same initial risk distance to TP1 and the TP2 policy. The public TP2 research entry point still delegates to that policy. For approval-close entries, TRADE_OPENED records the observed parent bias, sweep wick, displacement close, approval range bounds, absolute ATR and initial risk distance beside the entry, SL and targets. When the engine has a construction handover, the existing event logger records it on that same event.

The paired comparison uses XAUUSD M15, account C, 6,072 bars and corpus SHA-256 `69cc596fd09d91e96a46961e5eedd1530eb3bfc3bc83b47964a052bdf3881c71`.

## Paired backtest result

Baseline run `run_20261112_192352` and candidate run `run_20261112_192407` used the recorded 6,072-bar XAUUSD corpus and the same parameter fingerprint, `7de09f6233b712f0136fc1bf1d2a51322b5b7c65395c75b035d0f96db689d613`.

The 525 engine event rows matched on event, timestamp, bar index, state transition, direction, price and reason. All five engine-opened plans matched on entry, stop, TP1, TP2 and risk fraction. The candidate recorded equation inputs on all five. Both trade journals closed two trades and reported +3.7611R net. The booked trades matched on entry, fill, stop, targets, exit, size and P&L. The 24 focused equation and thesis-entry tests passed.

This comparison establishes parity on the recorded XAUUSD window. Repository-wide validation is tracked in the candidate completion manifest.
