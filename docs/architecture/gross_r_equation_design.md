# One gross-R equation for every family, walker, ledger and account rule

**Status: DESIGN PROPOSAL, 2026-11-13. Nothing here is implemented.** Decisions D1 to D5 below need the user's answer before any code or config changes. Builds on the H4-to-M15 equation in [crt_parent_to_trade_equation.md](crt_parent_to_trade_equation.md) (Codex, merged from `codex/crt-equation-candidate` 6c990f67) and on the setup identity, reward-share and S10 work on `claude/crt-equation`. Codex's uncommitted FM-298..FM-302 work is cited from its notes, not merged.

## 1. Symbols (one meaning each)

| Symbol | Meaning | Today's code name(s) |
|---|---|---|
| d | +1 LONG, -1 SHORT | `direction` |
| E | entry **level** (the price the equation uses) | CRT: approval close `candle.close`; S10: `StrategyResult.entry`; ledger `entry_raw` |
| E_f | entry **fill** (E plus spread and slippage) | ledger `entry_fill` |
| SL | initial stop level | `sl_price`, `initial_sl_price`; CRT `stop_price()` |
| R0 | initial risk in price: d(E - SL) > 0 | CRT `risk_dist`; `Trade.original_risk_distance` (entry_price = E, not the fill) |
| TP2 | E + d k2 R0, k2 = 2 (TP2 is final, user rule) | `tp2_price`; config `tp2_atr_multiplier` (name says ATR, value multiplies R0) |
| X | exit **level**: TP2, SL, or a structural-exit close | ledger `exit_price_raw`; walkers' exit price |
| X_f | exit fill | ledger `exit_fill` |
| ATR_a | absolute ATR in price at the approval bar (FM-074) | `atr_abs`; not FM-041 `atr` (close-relative) |
| c | round-trip cost in price per unit | `instrument_specs.XAUUSD.round_trip_cost` via `ComponentCostModel` (measured: 0.35 USD/oz on a stop, 0.26 on a target) |
| K | account stop budget in money, all-in (cost inside it) | account C/D: $90 (`max_sl_fraction_of_trade` x investment) |

## 2. The equations

**Gross R (the one definition):**

    G = d (X - E) / R0          TP2 -> G = +2 exactly,  SL -> G = -1 exactly

**Net R:**

    N = G - (cost in price) / R0      cost = d(E_f - E) + d(X - X_f)   (entry and exit legs, measured)

**Money (what FundedNext measures):** lots q are sized so a full stop including its cost never loses more than K:

    q = floor_lot( K / (contract x (R0 + c_stop)) )      USD = q x contract x d (X_f - E_f)

FundedNext's target, daily loss and maximum loss are all on this USD balance, before tax and before the reward share (`firm_rules` C0.1-C0.3). The trader's payout is `reward_share x max(profit, 0)` (C0.5), and tax applies after that.

**Expectancy and break-even win rate** for a 2R target with stop/target exits only:

    E[N] = p (2 - c_tp/R0) + (1 - p)(-1 - c_sl/R0)  =  3p - 1 - cost_R
    p*   = (1 + cost_R) / 3

With cost_R about 0.08R (CRT-0003: G 2.000, N 1.804 on R0 = 2.94) the break-even win rate is about 36%. Cost in R falls as R0 grows, so a family with wider stops needs a lower win rate to break even (not measured per family here). A structural-exit walker adds a third term: sum over j of P(j) E[G | j], with G between -1 and +2.

**Selection, not pricing.** Every admission filter (session, H4 bias, Ultron FM-298..FM-301, Codex's FM-302 timing, a firm's daily gate) changes which plans are taken. None of them changes G, N or the money equation for a taken plan. A filter earns its place only if E[N | selected] > E[N | all] out of sample and the frequency still meets the goal.

## 3. Where the repository disagrees today (verified 2026-11-13)

| # | Disagreement | Evidence | Effect |
|---|---|---|---|
| A1 | The ledger's `pnl_rr_raw` divides the raw move by the **filled** risk: (X - E) / (E_f - SL). | `src/runtime/backtest_v2.py:1744-1746` | CRT-0003: G = (4355.185 - 4349.300)/2.943 = **2.000**, ledger raw = 5.885/3.118 = **1.888**. "Gross" in the ledger is not the equation's gross, and not the walkers' gross (Codex `crt_exit_walk`, `forward_walk`, both 2.00). |
| A2 | G001 `avg_rr.min = 2.0` is checked against **net** R. | `backtest_v2.py:2400` feeds `avg_rr = m.avg_rr_net`; active config `goal.avg_rr.min = 2.0` | With TP2 at exactly 2R gross, net R is below 2 on every trade, so the goal fails **even at 100% wins** (the 3-month run: 2 of 2 at TP2, avg 1.88). |
| A3 | G001 `risk_per_trade.target = 0.005` vs account C/D 1.5% ($90). | active config `goal` vs `capital_management.accounts.C` | two different "1R" money sizes in one config. |
| A4 | `tp1_atr_multiplier_*` / `tp2_atr_multiplier` names say ATR; the values multiply R0. | `crt_engine_v2.py` `build_trade` / `target2_price` | already noted in Codex's equation doc; names mislead every reader. |
| A5 | Stops differ by family: CRT = sweep wick -/+ 0.2 ATR_a; S10 = close -/+ 1 ATR. | `stop_price()`; `s10_trap_strategy.py:177-185` | fine if every family reports G against its own R0; R0 must be recorded per trade (setup identity does this for CRT). |
| A6 | Walkers differ: `forward_walk` (SL-first, fixed SL/TP), Codex `crt_exit_walk` (adds STOPPED_STRUCTURAL), ledger (intrabar, cost legs). | the three modules | a gross-R number is only comparable with its exit model named. |
| A7 | "R" for the firm: FundedNext limits are money; a $90 all-in K means one full stop is about -1.0R money but the price R0 differs per trade. | `firm_rules`, `position_sizing` | money R = USD / K; lot flooring makes it slightly below N x K. |

## 4. Decisions needed (user)

- **D1 Ledger gross.** (a) add a column `pnl_r_gross = d(X - E)/R0` beside the existing columns, nothing removed (recommended: additive, history readable); or (b) redefine `pnl_rr_raw` (every historical number moves).
- **D2 G001 average R.** (a) test **planned gross** reward:risk at TP2 (= 2.0 by construction, so it becomes a sanity check) and let `expectancy_r.min = 0.2` on net R carry the economics (recommended); (b) lower `avg_rr.min` to a net value such as 1.8; (c) keep it (unreachable).
- **D3 1R in money.** One value: K = $90 (account rule) and drop G001 `risk_per_trade 0.005`, or keep G001's 0.5%.
- **D4 Exit model of record** for comparing families: ledger intrabar with costs (recommended), with `forward_walk` and `crt_exit_walk` labelled as gross diagnostics.
- **D5 Names.** Rename `tp*_atr_multiplier` to `tp*_r_multiple` through a new config version (no switch), or document only.

## 5. What this does not claim

No edge. The equations are bookkeeping: they make CRT, S10 and any future family report the same G, N and money so that a filter or a family can be judged on one scale against the FundedNext limits. The in-sample results on record (CRT 2 trades, S10 +0.014R net, CRT+S10 +0.048R; Codex's FM-302 fitted on 3 winners) stay diagnostics.
