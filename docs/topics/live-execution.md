# Topic: Live Execution (live order/data path)

> **Topic-visibility unit.** The live-only path: how candles come in, how an approved decision becomes
> an MT5 order + Telegram alert, and where the kill-switch / drift sit. This is the path behind
> finding **F-010** (live PnL is UNVERIFIED — ExecutionPlanner + Ultron are exercised only here).
>
> Created: 2026-06-05 · Updated: 2026-10-15 · Status: living

## In plain language

### Paper outcome handoff (2026-10-20)

`LiveRailOrchestrator` connects closed bars through its feeder and decision hook to
`OrderManager`, a paper fill and `UltronLiveAdapter.register_fill`. The added
`settle_paper_trade(PaperSettlement(...))` handoff completes the **in-session**
paper lifecycle: identify the filled execution, confirm the full paper venue close,
book the supplied INR outcome, release its reserved risk, and append `TRADE_CLOSED`
to the same audit stream. `paper_report()` includes audit counts, balance, realized
P&L, remaining positions/risk and pending settlement audit writes.

The receipt requires `execution_id`, `symbol`, finite `realized_pnl_inr`, finite
nonnegative cumulative `daily_loss_pct` (percentage points for the current UTC day),
and a nonempty `source_ref` identifying the caller's evidence. The caller owns outcome
pricing and costs; the handoff does not compute an exit, currency conversion, fees,
tax or a market-performance result. Supplied daily loss cannot lower the adapter's
existing same-day loss. Reaching the gate's configured daily-loss limit blocks new
entries. This is bookkeeping, not verification of the external source's economics.

Only dry-run paper orders with legacy hook submission disabled can settle. Identical
receipt retries in the same process close and book once; conflicting receipts refuse.
A refused close retains the position and its risk. A final audit-write failure leaves
an identified pending audit, which an identical retry can flush without closing or
booking again. New entries are blocked until that pending audit is flushed.
Filled execution IDs cannot be reused, even after close.

Programmatic use with an already-running paper orchestrator:

```python
from runtime.live_rail_orchestrator import PaperSettlement

# Values come from the caller's recorded paper outcome, never a desired profit.
await rail.settle_paper_trade(PaperSettlement(
    execution_id=outcome.execution_id,
    symbol=outcome.symbol,
    realized_pnl_inr=outcome.realized_pnl_inr,
    daily_loss_pct=outcome.daily_loss_pct,
    source_ref=outcome.source_ref,
))
report = rail.paper_report()
```

This does not add automatic SL/TP simulation, broker reconciliation, restart recovery,
partial closes or a CLI settlement importer. Receipt idempotency is in memory. The
existing mark-to-market path has not been certified in INR by this change; the report
deliberately exposes booked balance rather than claiming verified equity or returns.
Synthetic integration coverage lives in `tests/test_paper_happy_flow.py`: controlled
feeder/signals and outcome values exercise the actual paper order manager, portfolio
adapter, audit and report. It does not prove a real candle generated an approved signal
through all four engines. `economic_claims_allowed` remains false; F-010 remains open.

In replay, candles come from CSVs and nothing is ordered. **Live** is the other half: candle fetchers
pull fresh OHLCV, a hooked live engine runs the same engines→planner→risk-gate spine, and an approved
trade is sent to **MT5** with a **Telegram** alert, behind a **kill-switch** and a human override gate.
Because headline ROI is measured in backtests, and the planner + Ultron only run on this live path,
the live profit-and-loss is **not yet verified end to end** (F-010). The old INOUT execution pipeline
was archived 2026-05-02; what remains live are the fetchers, bridges, and the hook.

## Code covered
- [`src/runtime/live_engine_hook.py:582`](../../src/runtime/live_engine_hook.py) — `HookedLiveEngine` — orchestrates engines → ExecutionPlanner → UltronRiskGate → kill-switch → alert → MT5; `process()` at :590.
- [`src/runtime/live_engine_hook.py:507`](../../src/runtime/live_engine_hook.py) — `LiveEngineContext` — DI container (orchestrator, regime, kill_switch, telegram, mt5, feature_store, feature_monitor).
- [`src/live/mt5_bridge.py:53`](../../src/live/mt5_bridge.py) — `MT5Bridge` — MetaTrader-5 order execution (send/close, account info; dry-run + lot clamping).
- [`src/live/telegram_bridge.py:51`](../../src/live/telegram_bridge.py) — `TelegramBridge` — signal / kill-switch / daily-summary alerts.
- [`src/inout/alphavantage_candle_fetcher.py:129`](../../src/inout/alphavantage_candle_fetcher.py) — `AlphaVantageCandleFetcher` — FX M15 OHLCV → CSV.
- [`src/inout/hummingbot_candle_fetcher.py:206`](../../src/inout/hummingbot_candle_fetcher.py) — `HummingbotCandleFetcher` — crypto OHLCV (Binance/Bybit/…) → CSV.
- [`src/execution/loop.py:31`](../../src/execution/loop.py) — `ExecutionLoop` — continuous tick pipeline (scan→rank→regime→allocate→gate→alert→override); `AlertManager`/`OverrideHandler` alongside.

- **Spine inventory (2026-09-03 citation pass — path existence on the GCMC spine join; not a behavior claim, not G001, not a file:line citation. Source still wins.:**
- [`src/live/__init__.py`](../../src/live/__init__.py)
- [`src/live/order_manager.py`](../../src/live/order_manager.py)
- [`src/inout/live_rail/__init__.py`](../../src/inout/live_rail/__init__.py)
- [`src/inout/live_rail/bar_builder.py`](../../src/inout/live_rail/bar_builder.py)
- [`src/inout/live_rail/binance_ws_adapter.py`](../../src/inout/live_rail/binance_ws_adapter.py)
- [`src/inout/live_rail/config.py`](../../src/inout/live_rail/config.py)
- [`src/inout/live_rail/factory.py`](../../src/inout/live_rail/factory.py)
- [`src/inout/live_rail/longport_adapter.py`](../../src/inout/live_rail/longport_adapter.py)
- [`src/inout/live_rail/ohlcv_replay_port.py`](../../src/inout/live_rail/ohlcv_replay_port.py)
- [`src/inout/live_rail/resilience.py`](../../src/inout/live_rail/resilience.py)
- [`src/inout/live_rail/tickdb_adapter.py`](../../src/inout/live_rail/tickdb_adapter.py)
- [`src/inout/live_rail/types.py`](../../src/inout/live_rail/types.py)
- [`src/runtime/live_rail_feeder.py`](../../src/runtime/live_rail_feeder.py)
- [`src/runtime/live_rail_orchestrator.py`](../../src/runtime/live_rail_orchestrator.py)
- [`src/runtime/__init__.py`](../../src/runtime/__init__.py)

## Ins / Outs

**Dashboard demo execution (2026-11-01):** `src/research/mt5_demo.py` is a separate,
research-only MT5 DEMO adapter exposed under Operations → MT5 demo. It verifies and
binds the terminal account, observes broker positions/orders/deals, and admits
reviewed manual full-position SL/TP orders through canonical account/risk/cost
checks plus broker preflight. Exact server/symbol contract review is mandatory;
the user-authorized BTCUSD margin profile overlays broker contract facts only in
the demo adapter. Explicit DEMO_ASSUMPTION cost buffers require order review and
are rejected by default cost/risk consumers. Final sends use the shared
entry guard and durable idempotent receipts; ambiguous outcomes require broker
reconciliation, never an automatic resend. It does not activate the production
bridge, run a strategy or claim live-loop/F-010 closure. SDK semantics follow the
[official order_send](https://www.mql5.com/en/docs/python_metatrader5/mt5ordersend_py)
and [order_check](https://www.mql5.com/en/docs/python_metatrader5/mt5ordercheck_py)
references; successful preflight does not guarantee execution.
- **Ins:** live OHLCV (fetchers) + per-tick features + portfolio state; config `get_prod_section("live_integration")` (mt5/telegram toggles, dry_run) and `get_prod_section("inout")`.
- **Outs:** MT5 orders, Telegram messages, and a per-tick `outcome` dict (incl. `drift_severity`, kill-switch block flags); trade outcomes feed `register_trade_outcome()` → kill-switch accounting.

## Entry points & validations
- **Reached via:** the live loop calling `HookedLiveEngine.process(...)` each tick; fetchers run as data-prep CLIs. (Distinct from `runtime.backtest_v2`, the replay path.)
- **Validated by:** kill-switch pre-check (blocks on tripped state), the human `OverrideHandler` gate (`AUTO_EXECUTE=False` default), dry-run modes on both bridges, and drift detection at [`src/runtime/live_engine_hook.py:676`](../../src/runtime/live_engine_hook.py) (`_drift_severity` — logged, per F-008). **Gap:** no end-to-end live-PnL replay yet (F-010 OPEN).

## Tests
- [`tests/test_live_integration.py`](../../tests/test_live_integration.py) — Telegram/MT5 bridge modes, lot clamping, `register_trade_outcome` + kill-switch trip, hook singletons.
- [`tests/test_execution_loop.py`](../../tests/test_execution_loop.py) — AlertManager routing, OverrideHandler decisions, ExecutionLoop guards (pause / allocator-reject / risk-block / override-skip / happy path).

## Fits in architecture
The live tail of the spine ([`signal-flow.md`](../architecture/signal-flow.md)): same
`EngineRunner → … → UltronRiskGate` core ([`ultron-risk-gate.md`](ultron-risk-gate.md),
[`execution-planning.md`](execution-planning.md)) but with real I/O. Findings: F-010 (live PnL
unverified) and F-008 (drift not acted on) both live here.

## Discussion (filled in-session)
- **Risks:** 2026-06-05 — live PnL unverified (F-010): the planner + Ultron arm is only exercised here, so backtest ROI does not yet imply live ROI.
- **Blockers:** 2026-06-05 — `live_engine_hook` uses module-level singletons (lazy `_get_*`), a known decoupling blocker (Trd-M3); complicates isolated testing.
- **Need more info:** 2026-06-05 — inout execution pipeline archived 2026-05-02 (`archive/inout_legacy/`); only fetchers remain live. Confirm no caller still imports the archived controllers.
- **2026-10-15 — live SL anchor (CH-live-sl-anchor):** the live stop sat beyond the CURRENT bar's low/high while the backtest's sits beyond the displacement candle (or sweep wick). New strict key `execution_planner.live_sl_anchor`: `current_bar` (legacy, active) or `crt_engine_stop`, where `LiveRailFeeder` drives a shadow `CRTEngine` through `runtime/crt_bar_driver.CRTBarDriver` (the same driver `BacktestRunner.run` now uses) and the hook takes `ExecutionEngine.stop_price`; no setup in the plan's direction → reject `sl_anchor_unavailable:*`. Parity: full XAUUSD backtest identical before/after the driver extraction (events/telemetry/summary; trades differ only in per-run minted ids); live shadow == batch-fed driver on 200 real bars (`tests/test_live_sl_anchor.py`, slow). Not activated; enabling it limits live trades to bars inside a CRT setup (3 of 400 bars carried a stop on one probe slice).
- **2026-09-03 — spine citation pass:** named 15 previously unreferenced spine paths under Code covered (path existence on the GCMC spine join; not a behavior claim, not G001, not a file:line citation. Source still wins.).
