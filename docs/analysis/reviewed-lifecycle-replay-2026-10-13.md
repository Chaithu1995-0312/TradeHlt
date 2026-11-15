# Reviewed lifecycle implementation and replay — 2026-10-13

Implemented as an explicit **reviewed_next_quote** comparison mode in the native CRT engine and BacktestRunner. The active production setup remains approval_bar_legacy. This is the user-reviewed frozen-sweep hypothesis, registered as **SEM-039**, with its deliberate difference from accepted TRS-03 retracement recorded in the meaning plane.

The first predeclared fresh period produced **one fill, one loss**. No scoring threshold, expiry cap or session allowance was loosened to obtain them. Broader predeclared periods were unnecessary and were not searched.

## Implemented lifecycle

1. At actual sweep→displacement confirmation, freeze the sweep identity, displacement identity, direction, ATR, canonical sweep-buffer stop and opposite range target.
2. Before each closed-bar retest/approval, evaluate close-inclusive structural invalidation and enabled expiry. Wick-only breaches are diagnostic. Invalidated/expired setups reset without reviving old shadow displacement memory.
3. Preserve the formed context across HTF clock changes; the reviewed frozen rule replaces legacy body-retrace/extension resets only in this mode. Existing limits remain 495 expansion bars /124hours, checked before retest and again at fill.
4. Closed-bar approval emits ORDER_READY. Native Phase5, drift/cooldown and EngineRunner gates still run. A downstream veto cancels the pending order; EngineRunner exceptions fail closed in reviewed mode.
5. Admit on the next executable quote only after decision availability. Recheck life, expiry, session, parent bias/objective, correct-side executable stop/target, net RR and minimum lot. At parent boundaries, a copy of the canonical parent feed advances with a timestamp/open-only quote, using saved closed candles. The normal feed later consumes the complete child once.
6. Freeze the filled stop for exit triggering, sizing and journal. The entire position exits at the frozen structural target or fixed stop. No TP1 partial/trailing or post-fill journal ATR widening runs in this mode. Both TP columns denote the same full-position structural exit.
7. Walk the fill candle for exits, including same-bar stops. Bid/Ask trigger side, gap-open loss and adverse slip are explicit; SL wins an ambiguous same-bar SL/TP touch.
8. Record formations, wick breaches, invalidations, expiry, submissions, admission, fill, cancellation and unfilled end-of-data orders. Trade.execution / execution_trace stores quote timing, plan, actual modeled prices, cost sources, lots, ordinary exposure and final net accounting.

The existing backtest.gap_reset_enabled /gap_reset_minutes guard is preserved. It cancels pending admission before a gap quote can fill, and ends formed context on a configured data gap; a weekend gap is not silently exempted. Earlier diagnostic runs that suppressed this guard are not the accepted replay. The final source also rejects retest_stop_guard=true in this mode, preventing a drifting current-ATR guard from being mixed with frozen invalidation.

The driver is BacktestRunner. No live broker driver, deployment, active-pointer change or live order is claimed.

## Frozen fresh-period evidence

- Corpus: data/mt5/XAUUSD_W2026-09-21-to-2026-10-12.csv.
- SHA256: ce0f63f02064a8b4e07cd38a40400d718c697d5fb37392b68cdfecae34cc137e.
- 1,469 native M15 rows;460 preceding context candles and1,009 candles in the selected Sep28–Oct12 analysis interval. The configured engine warmup is78 candles;460 is not the engine warmup.
- Broker-labelled timestamps, with the human-approved MT5_SERVER_NY_DST clock declaration. For this period, UTC+3.
- All recognized sessions remain admitted. Session features remain available for analysis.
- Ten formations across the full loaded corpus → six closed invalidations + two configured data-gap resets + one native structural-target build rejection + one filled setup. Five wick diagnostics are additional observations, not extra setups.

| Fill time, broker | Side | Executable entry | Fixed SL | Structural TP | Planned net RR | Exit fill | Result |
|---|---|---:|---:|---:|---:|---:|---|
| Oct12 08:30 | LONG |4184.82000|4184.01071|4202.18000|17.55361|4183.92071|SL within fill candle|

The approval bar label is08:15; its closed-bar information becomes available at08:30. The entry is that next quote, not the old retest close. Natural approval-close→next-open move of0.01 USD/oz is separately recorded and are not broker slippage.

Canonical hour/session feature columns still describe the decision feature row. Use execution_trace.fill_at and the fill session for execution-time grouping; do not relabel the decision feature as fill-time data.

This is a new eligible setup created by the changed lifecycle, not a forced fill of either legacy candidate. Legacy control reproduces the previous two trades and its reported positive accounting; its known stop-widening/cost discrepancies remain outside the reviewed mode.

## Entry, stop, costs and sizing equation

For direction d∈{+1,−1}, modeled executable entry E, fixed executable stop S, frozen target T, per-leg commission c, protective exit allowance uSL, market exit allowance uM and declared carry reserve q:

    ordinary_loss_per_oz = d(E-S) + uSL + 2c + q
    target_profit_per_oz = d(T-E) - uM - 2c - q
    planned_NetRR = target_profit_per_oz / ordinary_loss_per_oz >= 1.5

Spread and entry slippage are already in E. Exit trigger sides use Bid for LONG and Ask for SHORT. They are not charged again as a second financial haircut.

    lots = canonical size_trade_lots(
        risk_budget_INR, USDINR, ordinary_loss_per_oz,
        contract_size, lot_step, min_lot, max_lot)

    net_move_per_oz = d(exit_fill-E) - 2c + signed_swap
    pnl_INR = canonical usd_quote_pnl_inr(net_move_per_oz, contract_size, lots, USDINR)

The stop distance, cost allowance and lot floor determine exposure. A gap may exceed the ordinary budget. The raw filled stop is the exact stop the engine triggers and the journal records; there is no journal-only widening.

RR1.5 means profit of1.5 times modeled loss allowance. With loss budget30% of an allocation, this is45% of that allocation as planned profit; it does not promise recovery/profit equal to the entire allocation. The allocation itself is a risk-design reference here, not demonstrated broker margin usage.

## Both account options

The two allocation examples are represented by a fixed risk budget of30% of allocation, with compounding disabled. Option A's30% rule is an explicit carried-forward comparison assumption; Option B specified it directly. Both allocations are10% of account capital, so this is3% of initial account capital per trade.

Contract size100oz/lot, FX84 INR/USD, strategy lot step/min0.01, max10lots are reused from the canonical account/spec path.

| Arm | Initial capital | Allocation | Risk budget/trade | Lots | Net total | Final capital |
|---|---:|---:|---:|---:|---:|---:|
| Existing account-risk baseline |₹100,000|—|1% account basis|0.12|−₹987.12|₹99,012.88|
| Option A |₹1,000,000|₹100,000|₹30,000|3.64|−₹29,942.64|₹970,057.36|
| Option B |₹100,000|₹10,000|₹3,000|0.36|−₹2,961.36|₹97,038.64|

The baseline retains its existing compounding setting. A/B use fixed allocation budgets; no risk cap or live broker sizing rule is bypassed because these are replay account scenarios. Lot flooring makes Option B risk less than3% per fill; the two account percentage losses need not be identical.

## Cost basis and gaps

Profile: [reviewed_lifecycle_20261013.json](../../configs/research/reviewed_lifecycle_20261013.json).

- Full modeled spread0.09 USD/oz, commission0.04 USD/oz/side, entry/protective/market-exit slip allowance0.09 USD/oz.
- On this intraday stop exit, the Bid-price gross→net cost is0.35 USD/oz: spread0.09 + entry slip0.09 + exit slip0.09 + round-trip commission0.08. It is charged once.
- Spread was captured over14days. Entry STOP slippage references are seven historical Aug6 fills. They are proxies for market entry, protective SL and TP-triggered market exits; separate measured exit slippage remains UNKNOWN.
- TP and administrative/timeout exits are modeled as market executions and pay the declared market-exit allowance. They do not silently inherit limit-order zero slippage.
- Current captured swap rates: LONG−0.5759 /SHORT+0.39793 USD/oz/night. Weighted broker-midnight rollovers with Wednesday triple are a declared historical proxy, not verified historical charged rates or rollover timing. Missing overnight rates raise; they never become free carry.
- Carry reserve0 is explicitly an intraday allowance. Planned RR is conditional on it; an overnight outcome can differ. The observed fill exited intraday, so its booked swap is0.
- Actual historical Bid/Ask series, actual broker fills/slippage, historical funding charges and real execution latency remain UNKNOWN. The corpus is explicitly treated as Bid OHLC, with Ask modeled by spread.
- Structured evidence retains a selected-entry stress overlay: full spread0.40 and0.32 entry/exit slip, with commission unchanged. It is an overlay on selected trades, not a new eligibility replay. It is separate from proxy net and gross results.

ComponentCostModel was moved without changing its legacy mathematics into core.execution_costs; research.costs keeps compatibility exports. SEM-039 owns the new order-specific quote economics. Runtime does not import research for its cost authority.

## Validation and repeatability

- Broad lifecycle/legacy/sizing/cost/meaning suite:322passed,4skipped before the final parent-clock correction. After that correction, lifecycle plus citation checks:25passed. Additional required checks are recorded by the completion validator.
- After restoring the configured gap guard and checking incompatible legacy-stop settings:48 lifecycle/legacy entry tests passed.
- Geometry/feature-math checks:55passed; no census site regeneration was needed.
- Final native replay repeated with construction/bar observations enabled: all trade economics and normalized events match.
- Legacy control trades/events match the prior5f26e23 session-all replay. Only run_id /execution_intent_id and explicitly named trace/identity metadata are excluded; no price, stop, target, cost, volume or outcome is excluded.
- Every reviewed fill has net RR≥1.5, identical engine/journal/sizing stop, ordinary exposure within budget, and independently reconciled INR cashflow.
- Initial construction floor:136passed,1failed on the existing session-log entry-count cap.
- Broad governance floor snapshot:838passed,4skipped,13failed. Two owned documentation/export failures were corrected; affected lifecycle/citation/evidence/export checks then passed34/34. Remaining broad-floor failures involve archive/hash/debt inventories and the existing log cap; the full floor is not claimed green.
- Nonzero fills demonstrate execution reachability. One loss does not establish an edge, a best session or strategy profitability.

[Structured evidence: all arms, lifecycle audit, prices, costs, cashflow and hashes](evidence/reviewed-lifecycle-replay-2026-10-13/summary.json).
[Change impact manifest](../governance/build_manifests/CH-reviewed-lifecycle-2026-10-13.impact.json).
[Executed completion checks](../governance/build_manifests/CH-reviewed-lifecycle-2026-10-13.completion.json).

To reproduce, use utils.isolated_config_root.build_config_root with v2_htfcrt_2026_08, copy the declared profile into setup.reviewed_execution, set entry_semantics=reviewed_next_quote, target_policy=structural_tp2 and backtest.sl_anchor=sweep_extreme, then run its existing run_backtest on the exact corpus above. A/B additionally set initial_capital, risk_pct_per_trade=.03 and use_compounding=false in the isolated copy. The committed active production configuration is unchanged.
