# H4 parent CRT to M15 trade equation

Recorded 2026-11-13. Baseline observed in the checkout is the version selected by [ACTIVE_VERSION](../../configs/production/ACTIVE_VERSION), v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11. Use each run's saved configuration for historical comparisons. The wider walk is documented in [Target State Equation](target_state_equation.md).

## Flow and variables

Symbols follow the one table in [Execution State Equation, section 12 Notation](execution_state_equation.md) (2026-11-14): `d` direction, `s` the sweep bar's extreme, `D_C` the displacement bar's close, `M = abs(D_C - s)`, `E` entry, `SL` stop, `r` the stop distance, `m1` the TP1 multiple, `bP` the H4 parent bias. A result written in R is a price move divided by `r`. The H4 parent's own step-by-step rows are Card 11 of that document.

| Stage | Equation or decision | Evidence to retain |
|---|---|---|
| H4 parent | C1 sets a range. C2 sweeps an edge. C3 confirms bias bP in {-1, +1}. Outside C3 the bias is 0. At M15 approval, allow bP = 0 or bP = d. | Parent candle identity, bias and availability timestamp |
| M15 sweep | A single low sweep gives d = +1 and wick s = low. A single high sweep gives d = -1 and wick s = high. A dual sweep produces no M15 sweep event. | Setup identity, direction, sweep candle, wick and range identity |
| Displacement | A body in direction d and a close beyond s in direction d must also pass the engine's checks: body >= 1.2 * ATR (`atr_min_displacement`), body ratio >= 0.65 (`params.body_ratio_min`), candle range >= 1.0 * ATR (`params.atr_multiplier_min`), and the sweep no older than 40 bars (`max_sweep_age_candles`). Retain displacement close D_C. | Displacement candle and ATR at that check |
| Expansion | A candle in direction d must close beyond D_C. With positive ATR, d * (C - D_C) must be at least 0.3 * ATR (`params.expansion_atr_min_distance`). | Expansion observation and its ATR |
| Reset geometry | M = abs(D_C - s). For M > 0 the adverse retracement is d * (D_C - C) / M and the extension is d * (C - s) / M. Reset when the retracement is above 0.786 (`retrace_reset_pct`, strict) or the extension reaches 2.618 (`extension_reset_fib`). The logged reason strings still read "50% retrace hit" and "1.618 extension hit": they are kept for the terminal-reason map and do not state the thresholds. Apply the registered reset policy with its state and clock guards. | Sweep wick and displacement close shared across both checks |
| Swept-edge retest | With the active RANGE edges h_ref and l_ref (not the retest bar's high and low), depth = C_r - l_ref for a long and h_ref - C_r for a short. The active band is 0.1 * ATR (`retest_min_depth_atr_fraction`) through max(0.15 * (h_ref - l_ref), 0.3 * ATR) (`params.retest_depth_max`, `params.retest_atr_depth_fraction`), with the separate displacement-strength check (FM-028 <= 2.0). Source: `retest_geometry.py` `evaluate_retest_geometry`. | Retest bar, active range, ATR and cached features |
| Approval | Apply engine confirmation and decision gates. At approval a, E = C_a. With m = (h_ref + l_ref) / 2 of the active RANGE (not the approval bar), the range position condition is d * (E - m) <= 0: a long must enter at or below the midpoint, a short at or above it. Source: `crt_engine_v2.py` range position filter. Apply the recorded H4 bias available at a. | Decision bar and result, approval range, approval ATR and H4 evidence |
| Trade plan | SL = s - d * (0.2 * ATR_a). r = d * (E - SL). Reject r <= 0. TP1 = E + d * m1 * r. TP2 = E + d * 2 * r. | Initial entry, stop, risk distance, targets and intent |

The active TP1 multiples m1 are 0.8 for pullback, 1.0 for reversal, 1.2 for liquidity sweep and 1.5 for breakout. The legacy config key names say ATR, while the target calculation uses the initial stop distance r. Account admission, fills and outcomes are downstream of price construction.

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

## CRT approval and EngineRunner admission

| Term | Meaning in this flow |
|---|---|
| CRT, HTF, H4, M15 | CRT state machine, higher timeframe, four-hour parent, and 15-minute execution bars |
| OHLCV, EMA, ATR | Open, high, low, close, volume. Exponential moving average. Average true range. |
| E, SL, r, TP1, TP2 | Entry, stop loss, initial price distance from entry to stop, and first and second take-profit prices |
| FM, SP, TRS | Formula identity, structural predicate, and trading concept contract |

CRT uses the registered sweep and transition predicates, FM-074 absolute ATR, FM-240 expansion distance, FM-241 extension level and FM-236/242/243 approval scores. TRS-04, TRS-05 and TRS-06 own entry, stop and target semantics. The candidate prices the plan at the approval close and passes it to EngineRunner for a separate admission decision.

1. FM-298 classifies the approval bar. Trend requires the EMA spread, momentum and configured trend confirmation. Otherwise volatility_ratio <= range_volatility_threshold selects range. The fallback is neutral.
2. FM-299 scores the breakout vote as clip((abs(ema_spread) + abs(momentum_score)) / 2, 0, 1). FM-300 scores the trap vote as zero if sweep_detected <= 0, otherwise clip(disp_strength, 0, 1). The canonical approval-bar inputs are FM-030/031, FM-024, FM-054, FM-059 and FM-020.
3. FM-301 selects breakout for trend, trap for range, and the higher score for neutral. Subtract the regime penalty and the zero-direction penalty, clip to [0, 1], and compare with the warmup threshold or the rolling percentile. Admission through this stage also requires daily_count < max_trades_per_batch.
4. The enabled governor requires a valid candle timestamp before evaluating that score or touching quota. Missing or invalid timestamps return ultron_gate:invalid_candle_timestamp. Valid timestamps retain their existing date semantics.

CRT-0002 and CRT-0005 both had sweep_detected = 0 on their approval bars, so FM-300 returned score 0 and direction 0. The focused replay through the enabled governor returned ultron_penalty for both. The earlier CRT sweep remains in the construction handover and anchors SL. Substituting it for the approval-bar feature would change the trap model policy.

## Missed setups in XAUUSD run_20261112_192407

Audit scope is the unbooked setups that reached BEGIN_SOFT_CONF on the 6,072-bar XAUUSD M15 parity-candidate run. Dates below are in UTC. The gross counterfactuals use approval-bar close and the run's original trade pricing. Each plan is walked independently from the next bar with the [canonical CRT exit walker](../../src/execution/primitives/crt_exit_walk.py). These outcomes exclude costs and portfolio admission. Pricing reconstruction matched all four recorded prices on five engine-opened control plans.

### Aug 27 short that reached TP2

**Reviewed.** Bar 1309, Aug 27 16:15. SHORT entry 4607.67, SL 4621.463571, TP2 4580.082857. The exit walk reached TP2 on Aug 28 at 01:30 for +2.00R gross.

The recorded veto was off_session:OFF_SESSION. CRT's configured NEWYORK trading window ended at 15:59 UTC. The approval bar's FM-052 session was NEWYORK, and the downstream session adapter passed it. Replaying the same bar independently through EngineRunner's regime functions returned range, selected trap_engine, and produced score 0 and direction 0 from sweep_detected = 0. The legacy gate returned regime_range_no_direction and the enabled governor returned ultron_penalty. The session veto and the reproduced downstream veto are both inputs to the future fix. Full admission for this counterfactual remains unmeasured.

### Unbooked LONG setups

| Engine bar | Approval UTC | Recorded refusal | Counterfactual exit | Gross R | Review |
|---|---|---|---|---:|---|
| 1536 | Sep 1 04:00 | OFF_SESSION | STOPPED_STRUCTURAL | -0.306828 | Reviewed |
| 1930 | Sep 7 10:30 | OFF_SESSION | STOPPED | -1.000000 | Reviewed |
| 2189 | Sep 10 08:45 | regime_range_no_direction | STOPPED_STRUCTURAL | -0.124434 | Reviewed |
| 2902 | Sep 22 03:00 | OFF_SESSION | STOPPED_STRUCTURAL | +0.082657 | Reviewed |
| 3688 | Oct 2 15:30 | inverted_sl_long | Build refused. Entry 4134.87, computed SL 4135.214286. | — | Reviewed |
| 4199 | Oct 12 05:15 | OFF_SESSION | STOPPED | -0.840909 | Reviewed |
| 5347 | Oct 28 16:15 | OFF_SESSION | STOPPED_STRUCTURAL | +0.027507 | Reviewed |
| 5435 | Oct 29 15:15 | regime_range_no_direction | STOPPED | -1.000000 | Reviewed |

Seven valid unbooked LONG plans totaled -3.162007R gross. None reached TP2. The booked LONG control, CRT-0003 on Sep 18, reached TP2 on the next bar at 14:00 UTC.

### Execution-stage reconciliation

All five EXECUTION transitions match the five TRADE_OPENED bars. CRT-0001 (1364), CRT-0002 (2189) and CRT-0005 (5435) were refused at admission. Their independent exit walks returned -1.000000R, -0.124434R and -1.000000R gross, respectively. CRT-0003 (2761) and CRT-0004 (4604) were booked at TP2, with reported ledger gross results of +1.8877R and +1.9752R. Bar 1309 is the only reviewed unbooked plan that reached +2R gross, and it was stopped before EXECUTION by the session filter.

### Successful +2R replay and upstream stages

Review decision, 2026-11-13. For the missed-setup outcome review, treat the CRT session filter as an observation. Mark bar 1309 **Successful trade in replay**, +2.00R gross. Retain the historical OFF_SESSION event and the separate isolated ultron_penalty result. The original journal contains no fill for this setup. This decision changes the review label only.

| Stage | Engine bar | UTC | Recorded evidence |
|---|---:|---|---|
| SWEEP | 1246 | Aug 27 00:30 | SHORT. High 4619.17 swept h_ref 4606.88. Close 4606.27 returned below h_ref. |
| DISPLACEMENT | 1266 | Aug 27 05:30 | Bearish bar, open 4617.17 and close 4605.35. |
| EXPANSION | 1271 | Aug 27 06:45 | Bearish close 4600.31, a 5.04 extension below the displacement close. |
| RETEST and BEGIN_SOFT_CONF | 1308 | Aug 27 16:00 | Retest depth 2.29 against ceiling 3.47336. Construction handover recorded. |
| Approval checks | 1309 | Aug 27 16:15 | Effective score 0.352886. SHORT entry close 4607.67 was above range equilibrium 4595.495. H4 was RANGE_C1 with bias NONE. The run logged OFF_SESSION and reset here. |
| TP2 in replay | 1342 | Aug 28 01:30 | Low 4578.43 crossed reconstructed TP2 4580.082857. The exit walker returned +2.00R gross. |

Both booked TP2 controls had the same upstream sequence through BEGIN_SOFT_CONF. CRT-0003 used engine bars 2688, 2720, 2724 and 2760 for SWEEP, DISPLACEMENT, EXPANSION and RETEST. CRT-0004 used bars 4291, 4324, 4325 and 4603. All three had H4 bias NONE at approval. These are observations from three setups, with no claim about how predictive the stages are.

### Lifecycle timing audit

Elapsed time uses recorded UTC candle labels. Bar counts use engine-index differences and exclude intervals without an engine candle.

| Setup | SWEEP to approval decision | Approval to TP2 | SWEEP to TP2 |
|---|---:|---:|---:|
| Aug 27 short, bar 1309, replay | 15h 45m (63 bars) | 9h 15m (33 bars) | 25h (96 bars) |
| Sep 18 LONG, CRT-0003, booked | 19h 15m (73 bars) | 15m (1 bar) | 19h 30m (74 bars) |
| Oct 16 SHORT, CRT-0004, booked | 81h 15m (313 bars) | 1h 30m (6 bars) | 82h 45m (319 bars) |

Across the 14 setups with BEGIN_SOFT_CONF, SWEEP to decision ranged from 4h to 81h 15m (16 to 313 bars), with median 12h 30m (46 bars). Three took at least 24h. The longest wait was EXPANSION to RETEST, at 72h 30m for CRT-0004. Across the 14, EXPANSION to RETEST had a 6h 15m median and a 30m to 72h 30m range. RETEST to decision was 15m on every observed setup. The August replay's 25h consists of 15h 45m of setup formation and 9h 15m of hypothetical post-approval price movement.

### Frozen transition-timing replay

Select a setup when SWEEP to DISPLACEMENT is at least 4h 52m 30s and EXPANSION to RETEST is at least 6h 15m. The cutoffs are the discovery-run medians and are unchanged in the historical comparison. Both inputs are elapsed UTC time known before the approval decision.

| XAUUSD M15 corpus | Plans selected | TP2 selected | Selected gross R | Selected mean R | All valid gross R |
|---|---:|---:|---:|---:|---:|
| Aug–Nov 2026 discovery, run_20261112_192407 | 4 of 12 | 3 of 3 | +5.875566 | +1.468892 | +1.366406 |
| May 2024–Nov 2025 historical, run_20261111_060809 | 6 of 40 | 2 of 11 | +1.185185 | +0.197531 | +3.421184 |

The older window excludes eight zone or H4-bias rejections and eight invalid plans from its 56 soft-confirmation events. The discovery window excludes two invalid plans from 14 events. The price reconstruction matched all four recorded prices on all 26 engine-opened controls. OFF_SESSION was recorded as an observation. Plans were replayed independently using the canonical gross exit walker.

In the historical window the combined rule raised mean gross R from +0.085530 to +0.197531 while reducing total gross R from +3.421184 to +1.185185. The 14 valid plans below both timing cutoffs returned +5.304280R gross with five TP2 outcomes. The historical window is disjoint from the discovery run and has prior training use. Keep both durations as observations for further research. No admission rule was changed.

### FM-302 timing candidate

Let T_sd = elapsed seconds from SWEEP to DISPLACEMENT and T_er = elapsed seconds from EXPANSION to RETEST. The inactive timing candidate adds the admission condition T_sd >= 17,550 AND T_er >= 22,500. It uses the four recorded setup timestamps. Missing time, mixed timestamp awareness or invalid stage order produces a timing-specific refusal. The prior equation candidate supplies the control configuration. Entry, SL, TP1, TP2, session rules and account policy are inherited.

#### Backtest result

Timing candidate run_20261112_210707 and saved control run_20261112_192407 used 6,072 XAUUSD M15 bars, account C, and corpus SHA-256 69cc596fd09d91e96a46961e5eedd1530eb3bfc3bc83b47964a052bdf3881c71. Both booked CRT-0003 and CRT-0004 at TP2, with matching entry, stop, targets, fill, exit, size and P&L. Both reported +3.8630R gross and +3.7611R net.

FM-302 rejected CRT-0001 and CRT-0005 before EngineRunner because SWEEP to DISPLACEMENT was below the minimum. The control refused these setups later for low_score and regime_range_no_direction, respectively. No P&L was booked for either timing veto. The Aug 27 +2R counterfactual still stopped at the original CRT session filter. The timing candidate is inactive.

### Claude reporting and handover integration

The trade journal records plan_initial_risk from Trade.original_risk_distance at booking. Realized pnl_r_gross divides the signed raw price move by that frozen plan risk. The existing pnl_rr_raw and pnl_rr_net fields retain their ledger denominators. G001 avg_rr measures planned TP2 reward-to-risk on the same original risk basis, while expectancy_r uses realized net R. The aggregate report exposes avg_planned_tp2_r and avg_realized_net_r alongside its legacy avg_rr field.

Construction handover events carry a linked construction_handover_levels observation with the same handover ID. It records the swept founding boundary, sweep wick and retest policy. The retest range edge is present for the swept-edge policy. The hashed handover payload retains its existing schema and identity.

The account D example, payout analysis helper and S10 preregistration are available for inactive research. This integration leaves the active account selection untouched.

The account C timing rerun processed 6,072 XAUUSD M15 bars from 2026-08-06 18:30 through 2026-11-06 21:45 UTC. It matched the control for all six setup decisions, the two TP2 trades and their legacy trade values. CRT-0003 and CRT-0004 each realized 2.0000R on original plan risk. Total legacy raw and net R were 3.8630R and 3.7611R. G001 passed the planned TP2 requirement at 2.0R and reported realized net expectancy of 1.880572R. Overall G001 failed on minimum trade frequency, 0.961792 versus 20 per month. The event log carried 19 linked handover level observations. Run ID: `run_20261113_065430`.
