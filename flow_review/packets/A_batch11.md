
============================== PACKET A-0293 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0293 (tier A) - root runtime.live_rail_orchestrator:LiveRailOrchestrator.run_bars
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveRailFeeder.as_trade_data -> CRTShadowEngine.stop_for [i] -> OrderManager.to_position [i] -> UltronLiveAdapter.register_fill [i] -> LiveRailOrchestrator.ingest_closed_bar [i]
- Called from: agent.modes.pipeline_mode:_live_dry_run, runtime.live_rail_orchestrator:LiveRailOrchestrator._on_closed_bar, runtime.live_rail_orchestrator:LiveRailOrchestrator.run_bars
KNOWN (already recorded - do NOT re-report these):
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion

CODE (only these functions are under review; STUBS are context only)
### runtime.live_rail_feeder:LiveRailFeeder.as_trade_data  (src/runtime/live_rail_feeder.py:142-197)
  142|     def as_trade_data(
  143|         self,
  144|         bar: ClosedBar,
  145|         portfolio_state: Mapping[str, Any],
  146|     ) -> dict[str, Any]:
  147|         if not self.ready():
  148|             raise RuntimeError(
  149|                 f"LiveRailFeeder.as_trade_data before ready "
  150|                 f"(n={len(self._bars)} warmup={self._warmup})"
  151|             )
  152|         to_dict = getattr(portfolio_state, "to_ultron_dict", None)
  153|         if callable(to_dict):
  154|             portfolio_state = to_dict()
  155|         last = self._bars[-1]
  156|         if bar.candle.timestamp != last.candle.timestamp:
  157|             raise ValueError(
  158|                 "LiveRailFeeder.as_trade_data: bar is not the last pushed bar "
  159|                 "(fail-closed — do not join features from a different close)"
  160|             )
  161|         assert self._last_features is not None
  162|         out: dict[str, Any] = {
  163|             "symbol": self._symbol,
  164|             "timeframe": self._timeframe,
  165|             "timestamp": bar.candle.timestamp,
  166|             "open": float(bar.candle.open),
  167|             "high": float(bar.candle.high),
  168|             "low": float(bar.candle.low),
  169|             "close": float(bar.candle.close),
  170|             "volume": float(bar.candle.volume),
  171|         }
  172|         for key in _PORTFOLIO_KEYS:
  173|             if key not in portfolio_state:
  174|                 raise KeyError(
  175|                     f"LiveRailFeeder: portfolio_state missing {key!r} (no silent default)"
  176|                 )
  177|             out[key] = portfolio_state[key]
  178|         if _FRAG2_KEY not in portfolio_state:
  179|             raise KeyError(
  180|                 "LiveRailFeeder: portfolio_state missing 'positions' (FRAG-2; no silent default)"
  181|             )
  182|         out[_FRAG2_KEY] = portfolio_state[_FRAG2_KEY]
  183|         for name, value in self._last_features.items():
  184|             out[name] = value
  185|         if self._crt_shadow is not None:
  186|             # The stop the backtest's ExecutionEngine would place now, per trade direction,
  187|             # or the reason it cannot (consumed by the hook's live_sl_anchor=crt_engine_stop).
  188|             out[CRT_SHADOW_KEY] = {
  189|                 d: dict(zip(("stop", "reason"), self._crt_shadow.stop_for(d))) for d in (1, -1)
  190|             }
  191|         missing = [k for k in REQUIRED_LIVE_TRADE_DATA_KEYS if k not in out]
  192|         if missing:
  193|             raise KeyError(
  194|                 f"LiveRailFeeder: missing required live trade_data keys: {missing}. "
  195|                 "Zero-fill is forbidden."
  196|             )
  197|         return out

### runtime.crt_bar_driver:CRTShadowEngine.stop_for  (src/runtime/crt_bar_driver.py:449-470)
  449|     def stop_for(self, direction: int) -> tuple[Optional[float], str]:
  450|         """The stop `build_trade` would place NOW for a trade in `direction` (+1 / -1).
  451| 
  452|         Returns (stop, "") or (None, reason). Never substitutes another anchor.
  453|         """
  454|         from config_layer.crt_engine_v2 import Direction
  455| 
  456|         engine = self.driver.engine
  457|         state = engine.state
  458|         if not self.driver.initialised:
  459|             return None, "crt_shadow_not_initialised"
  460|         if state.displacement_candle is None:
  461|             return None, "no_displacement_candle"
  462|         want = Direction.LONG if direction == 1 else Direction.SHORT if direction == -1 else None
  463|         if want is None:
  464|             return None, "invalid_direction"
  465|         if state.direction != want:
  466|             return None, f"direction_mismatch:engine={state.direction.name}"
  467|         stop = engine.executor.stop_price(state)
  468|         if stop is None:
  469|             return None, "stop_unavailable"
  470|         return float(stop), ""

### live.order_manager:OrderManager.to_position  (src/live/order_manager.py:126-139)
  126|     def to_position(
  127|         self, trade_plan: dict[str, Any], fill: FillReport, risk_pct: float
  128|     ) -> LivePosition:
  129|         return LivePosition(
  130|             symbol=fill.symbol,
  131|             direction=int(trade_plan["direction"]),
  132|             qty=fill.filled_qty,
  133|             entry=fill.avg_price,
  134|             stop_loss=float(trade_plan["stop_loss"]),
  135|             take_profit_1=float(trade_plan["take_profit_1"]),
  136|             risk_pct=risk_pct,
  137|             ticket=fill.ticket,
  138|             opened_at=fill.ts,
  139|         )
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_rail_feeder:LiveRailFeeder.ready  src/runtime/live_rail_feeder.py:138  `def ready(self) -> bool:`
- config_layer.crt_engine_v2:ExecutionEngine.stop_price  src/config_layer/crt_engine_v2.py:2533  `def stop_price(self, state: EngineState) -> Optional[float]:`  - The stop `build_trade` would place for the CURRENT state, or None when it cannot be
TRIVIAL (omitted, <= 4 lines): UltronLiveAdapter.register_fill, LiveRailOrchestrator.ingest_closed_bar

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7], core.ultron_live_adapter.LivePosition, to_dict

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0294 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0294 (tier A) - root runtime.live_rail_orchestrator:LiveRailOrchestrator.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveRailOrchestrator.__init__ -> LiveRailOrchestrator.run_until_bar_queue_empty [i] -> summarize_audit [i]
- Called from: scripts.live.run_live_rail:main
KNOWN (already recorded - do NOT re-report these):
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion

CODE (only these functions are under review; STUBS are context only)
### runtime.live_rail_orchestrator:LiveRailOrchestrator.__init__  (src/runtime/live_rail_orchestrator.py:86-98)
   86|     def __init__(self, ctx: LiveRailContext, *, report_path: Path | None = None) -> None:
   87|         if ctx.feeder is None:
   88|             raise TypeError("LiveRailContext.feeder is required (no hasattr fallback)")
   89|         self._ctx = ctx
   90|         self._tick_q: asyncio.Queue = asyncio.Queue(maxsize=ctx.cfg.queues.tick_maxsize)
   91|         self._bar_q: asyncio.Queue = asyncio.Queue(maxsize=ctx.cfg.queues.bar_maxsize)
   92|         self._stop = asyncio.Event()
   93|         self._report_path = Path(report_path) if report_path is not None else _REPORT_PATH
   94|         self.closed_bars_seen = 0
   95|         # process_attempts increments BEFORE hook.process(); process_calls only on return.
   96|         # Keeping them separate is what distinguishes "never reached" from "raised inside".
   97|         self.process_attempts = 0
   98|         self.process_calls = 0

### runtime.live_rail_orchestrator:LiveRailOrchestrator.run_until_bar_queue_empty  (src/runtime/live_rail_orchestrator.py:221-230)
  221|     async def run_until_bar_queue_empty(self) -> int:
  222|         """Alternative B helper: consume ingest_closed_bar items then stop."""
  223|         t_cons = asyncio.create_task(self._consume_bars())
  224|         await self._bar_q.join()
  225|         t_cons.cancel()
  226|         try:
  227|             await t_cons
  228|         except asyncio.CancelledError:
  229|             pass
  230|         return 0

### runtime.live_rail_orchestrator:summarize_audit  (src/runtime/live_rail_orchestrator.py:331-343)
  331| def summarize_audit(report_path: Path) -> dict[str, int]:
  332|     """Tally audit records by kind. Reporting only -- no decision reads this."""
  333|     counts: dict[str, int] = {}
  334|     if not report_path.is_file():
  335|         return counts
  336|     with report_path.open("r", encoding="utf-8") as fh:
  337|         for line in fh:
  338|             line = line.strip()
  339|             if not line:
  340|                 continue
  341|             kind = str(json.loads(line).get("kind", "UNKNOWN"))
  342|             counts[kind] = counts.get(kind, 0) + 1
  343|     return counts
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_rail_orchestrator:LiveRailOrchestrator._consume_bars  src/runtime/live_rail_orchestrator.py:254  `async def _consume_bars(self) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0295 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0295 (tier A) - root runtime.live_rail_orchestrator:LiveRailOrchestrator.from_prod_config
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveRailOrchestrator.from_prod_config -> LiveRailOrchestrator.from_config -> CircuitBreaker.__init__ -> build_port -> TickDBAdapter.__init__ -> BinanceWsAdapter.__init__ -> UltronLiveAdapter.__init__ -> OrderManager.__init__
- Called from: scripts.live.run_live_rail:main
KNOWN (already recorded - do NOT re-report these):
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion

CODE (only these functions are under review; STUBS are context only)
### runtime.live_rail_orchestrator:LiveRailOrchestrator.from_config  (src/runtime/live_rail_orchestrator.py:101-167)
  101|     def from_config(
  102|         cls,
  103|         cfg: LiveRailConfig,
  104|         *,
  105|         report_path: Path | None = None,
  106|         port: Optional[MarketDataPort] = None,
  107|     ) -> "LiveRailOrchestrator":
  108|         """``port`` overrides the configured venue (file-backed replay ports only).
  109| 
  110|         It exists so a certification run can substitute a historical-corpus port
  111|         without a caller reaching into the private context.
  112|         """
  113|         cfg.assert_safe_to_start()
  114|         if not cfg.enabled:
  115|             raise RuntimeError("live_rail.enabled=false — refuse to start")
  116|         if os.environ.get("LIVE_ENGINE_ENABLED", "0") != "1":
  117|             raise RuntimeError(
  118|                 "LIVE_ENGINE_ENABLED is not '1' — refuse to start "
  119|                 "(fail-closed; matches LiveEngineConfig.from_env)"
  120|             )
  121|         policy = ReconnectPolicy(
  122|             base_delay_s=cfg.reconnect.base_delay_s,
  123|             max_delay_s=cfg.reconnect.max_delay_s,
  124|             max_attempts=cfg.reconnect.max_attempts,
  125|         )
  126|         breaker = CircuitBreaker(fail_count_disable=cfg.reconnect.fail_count_disable)
  127|         if port is None:
  128|             port = build_port(cfg, breaker, policy)
  129|         # D11 (2026-09-30): sizing bridge context -- same declared instrument_specs +
  130|         # deposit-currency rate live_engine_hook's construction site uses, so this
  131|         # paper-rail gate and the main live hook can never disagree in units.
  132|         ultron = UltronRiskGate(
  133|             get_prod_section("ultron_risk_gate"),
  134|             instrument_specs=get_prod_section("instrument_specs"),
  135|             usd_inr_rate=float(get_prod_section("capital_management")["usd_to_inr_rate"]),
  136|         )
  137|         risk = UltronLiveAdapter(ultron, paper_balance=cfg.portfolio.paper_balance)
  138|         if cfg.order_venue is not OrderVenue.PAPER:
  139|             raise RuntimeError("factory refused non-paper order_venue")
  140|         orders = OrderManager(
  141|             PaperVenueExecutor(),
  142|             dry_run=cfg.dry_run,
  143|             fill_timeout_s=cfg.order_manager.fill_timeout_s,
  144|             allow_partial=cfg.order_manager.allow_partial,
  145|             allow_lot_clamp=cfg.order_manager.allow_lot_clamp,
  146|         )
  147|         hook = HookedLiveEngine(
  148|             LiveEngineConfig(enabled=False),
  149|             hook_submit_orders=cfg.hook_submit_orders,
  150|             ultron_gate=ultron,
  151|         )
  152|         feeder = LiveRailFeeder(
  153|             symbol=cfg.symbol, timeframe=cfg.timeframe,
  154|             crt_shadow=build_crt_shadow_if_configured(cfg.symbol),
  155|         )
  156|         ctx = LiveRailContext(
  157|             cfg=cfg,
  158|             port=port,
  159|             bars=BarBuilder(cfg),
  160|             risk=risk,
  161|             orders=orders,
  162|             hook=hook,
  163|             breaker=breaker,
  164|             ultron=ultron,
  165|             feeder=feeder,
  166|         )
  167|         return cls(ctx, report_path=report_path)

### inout.live_rail.factory:build_port  (src/inout/live_rail/factory.py:14-27)
   14| def build_port(
   15|     cfg: LiveRailConfig,
   16|     breaker: CircuitBreaker,
   17|     policy: ReconnectPolicy,
   18| ) -> Optional[MarketDataPort]:
   19|     if cfg.data_venue is DataVenue.TICKDB:
   20|         return TickDBAdapter(cfg)
   21|     if cfg.data_venue is DataVenue.BINANCE:
   22|         return BinanceWsAdapter(cfg, breaker, policy)
   23|     if cfg.data_venue is DataVenue.MT5_CANDLES:
   24|         return None
   25|     if cfg.data_venue is DataVenue.LONGPORT:
   26|         return LongPortAdapter()
   27|     raise RuntimeError(f"unknown data_venue {cfg.data_venue}")

### inout.live_rail.tickdb_adapter:TickDBAdapter.__init__  (src/inout/live_rail/tickdb_adapter.py:23-28)
   23|     def __init__(self, cfg: LiveRailConfig) -> None:
   24|         self._cfg = cfg
   25|         self._path = Path(cfg.tickdb.path)
   26|         self._speed = cfg.tickdb.speed_mult
   27|         self._require_clock = cfg.tickdb.require_clock_record
   28|         self._running = False

### inout.live_rail.binance_ws_adapter:BinanceWsAdapter.__init__  (src/inout/live_rail/binance_ws_adapter.py:32-47)
   32|     def __init__(
   33|         self,
   34|         cfg: LiveRailConfig,
   35|         breaker: CircuitBreaker,
   36|         policy: ReconnectPolicy,
   37|     ) -> None:
   38|         self._cfg = cfg
   39|         self._breaker = breaker
   40|         self._policy = policy
   41|         self._max_age_ms = cfg.binance.max_quote_age_ms
   42|         self._heartbeat_s = cfg.binance.heartbeat_s
   43|         self._ws_base = cfg.binance.ws_base
   44|         self._streams: list[str] = list(cfg.binance.streams)
   45|         self._running = False
   46|         self._last_bid: Optional[float] = None
   47|         self._last_ask: Optional[float] = None

### core.ultron_live_adapter:UltronLiveAdapter.__init__  (src/core/ultron_live_adapter.py:54-64)
   54|     def __init__(self, gate: UltronRiskGate, paper_balance: float) -> None:
   55|         self._gate = gate
   56|         self._state = LivePortfolioState(
   57|             account_balance=float(paper_balance),
   58|             total_open_risk_pct=0.0,
   59|             trades_today=0,
   60|             daily_loss_pct=0.0,
   61|             open_positions=0,
   62|             equity=float(paper_balance),
   63|         )
   64|         self._day: date | None = None

### live.order_manager:OrderManager.__init__  (src/live/order_manager.py:60-74)
   60|     def __init__(
   61|         self,
   62|         executor: VenueExecutor,
   63|         *,
   64|         dry_run: bool,
   65|         fill_timeout_s: float,
   66|         allow_partial: bool,
   67|         allow_lot_clamp: bool = False,
   68|     ) -> None:
   69|         self._ex = executor
   70|         self._dry_run = dry_run
   71|         self._timeout = fill_timeout_s
   72|         self._allow_partial = allow_partial
   73|         self._allow_lot_clamp = allow_lot_clamp
   74|         self._working: dict[str, FillReport] = {}
STUBS (callees outside this flow - signature + first docstring line only)
- core.ultron_risk_gate:UltronRiskGate.__init__  src/core/ultron_risk_gate.py:128  `def __init__(`  - Parameters
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- runtime.live_engine_hook:HookedLiveEngine.__init__  src/runtime/live_engine_hook.py:868  `def __init__(`
- runtime.live_rail_feeder:LiveRailFeeder.__init__  src/runtime/live_rail_feeder.py:99  `def __init__(self, *, symbol: str, timeframe: str, crt_shadow=None) -> None:`  - `crt_shadow`: a `runtime.crt_bar_driver.CRTShadowEngine`, only when
- runtime.live_rail_orchestrator:build_crt_shadow_if_configured  src/runtime/live_rail_orchestrator.py:50  `def build_crt_shadow_if_configured(symbol: str):`  - The feeder's shadow CRT engine when `execution_planner.live_sl_anchor` is
- inout.live_rail.bar_builder:BarBuilder.__init__  src/inout/live_rail/bar_builder.py:37  `def __init__(self, cfg: LiveRailConfig) -> None:`
- inout.live_rail.config:LiveRailConfig.assert_safe_to_start  src/inout/live_rail/config.py:218  `def assert_safe_to_start(self) -> None:`
TRIVIAL (omitted, <= 4 lines): LiveRailOrchestrator.from_prod_config, CircuitBreaker.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], cls, engines.live_engine.LiveEngineConfig, inout.live_rail.longport_adapter.LongPortAdapter, inout.live_rail.resilience.ReconnectPolicy, live.order_manager.PaperVenueExecutor

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0296 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0296 (tier A) - root runtime.live_rail_orchestrator:LiveRailOrchestrator.run_until_exhausted
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveRailOrchestrator.run_until_exhausted -> LiveRailOrchestrator._pump_ticks -> LiveRailOrchestrator._pump_bars -> BarBuilder.on_tick [i] -> _floor_period -> BarBuilder._close_bar -> UltronLiveAdapter.mark_to_market [i] -> BarBuilder.drop_in_progress [i]
- Called from: scripts.live.run_live_rail:main
KNOWN (already recorded - do NOT re-report these):
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion

CODE (only these functions are under review; STUBS are context only)
### runtime.live_rail_orchestrator:LiveRailOrchestrator.run_until_exhausted  (src/runtime/live_rail_orchestrator.py:177-200)
  177|     async def run_until_exhausted(self) -> int:
  178|         if self._ctx.port is None:
  179|             raise RuntimeError("run_until_exhausted requires a tick port")
  180|         await self._ctx.port.start()
  181|         try:
  182|             t_pump = asyncio.create_task(self._pump_ticks())
  183|             t_bars = asyncio.create_task(self._pump_bars())
  184|             t_cons = asyncio.create_task(self._consume_bars())
  185|             await t_pump
  186|             await self._tick_q.join()
  187|             t_bars.cancel()
  188|             try:
  189|                 await t_bars
  190|             except asyncio.CancelledError:
  191|                 pass
  192|             await self._bar_q.join()
  193|             t_cons.cancel()
  194|             try:
  195|                 await t_cons
  196|             except asyncio.CancelledError:
  197|                 pass
  198|             return 0
  199|         finally:
  200|             await self._ctx.port.stop()

### runtime.live_rail_orchestrator:LiveRailOrchestrator._pump_ticks  (src/runtime/live_rail_orchestrator.py:232-237)
  232|     async def _pump_ticks(self) -> None:
  233|         assert self._ctx.port is not None
  234|         async for tick in self._ctx.port.ticks():
  235|             if self._stop.is_set() or self._ctx.breaker.is_open():
  236|                 return
  237|             await self._tick_q.put(tick)

### runtime.live_rail_orchestrator:LiveRailOrchestrator._pump_bars  (src/runtime/live_rail_orchestrator.py:239-252)
  239|     async def _pump_bars(self) -> None:
  240|         try:
  241|             while not self._stop.is_set():
  242|                 tick = await self._tick_q.get()
  243|                 try:
  244|                     closed = self._ctx.bars.on_tick(tick)
  245|                     self._ctx.risk.mark_to_market(tick.symbol, tick.last)
  246|                     if closed is not None:
  247|                         await self._bar_q.put(closed)
  248|                 finally:
  249|                     self._tick_q.task_done()
  250|         except asyncio.CancelledError:
  251|             self._ctx.bars.drop_in_progress()
  252|             raise

### inout.live_rail.bar_builder:BarBuilder.on_tick  (src/inout/live_rail/bar_builder.py:55-88)
   55|     def on_tick(self, tick: NormalizedTick) -> Optional[ClosedBar]:
   56|         tick.validate()
   57|         if tick.symbol != self._symbol:
   58|             raise ValueError(f"BarBuilder: symbol {tick.symbol} != {self._symbol}")
   59|         period = _floor_period(tick.ts, self._tf)
   60|         emitted: Optional[ClosedBar] = None
   61| 
   62|         if self._start is None:
   63|             self._start = period
   64|         elif period > self._start:
   65|             gap = int((period - self._start).total_seconds() // self._tf)
   66|             if gap > 1:
   67|                 logger.error(
   68|                     "BarBuilder: BAR_BOUNDARY_MISS start=%s jumped_to=%s gap=%d — no synthetic bars",
   69|                     self._start, period, gap,
   70|                 )
   71|             emitted = self._close_bar()
   72|             self._reset(period)
   73|         elif period < self._start:
   74|             raise RuntimeError("BarBuilder: time-reversed tick (fail-closed)")
   75| 
   76|         px = tick.last
   77|         if self._open is None:
   78|             self._open = self._high = self._low = px
   79|         self._high = max(self._high, px)  # type: ignore[arg-type]
   80|         self._low = min(self._low, px)    # type: ignore[arg-type]
   81|         self._close = px
   82|         if self._volume_mode == "sum_size":
   83|             self._vol += float(tick.size)
   84|         else:
   85|             self._vol += 1.0
   86|         self._n += 1
   87|         self._bid, self._ask, self._mid = tick.bid, tick.ask, tick.mid()
   88|         return emitted

### inout.live_rail.bar_builder:_floor_period  (src/inout/live_rail/bar_builder.py:15-25)
   15| def _floor_period(ts: datetime, seconds: int) -> datetime:
   16|     """Floor the timestamp *label* to the period grid.
   17| 
   18|     XAUUSD M15 (F-080): engine day opens 01:00 broker; 00:00–00:45 slots are empty.
   19|     TickDB stamps MUST be on the same clock as the XAUUSD corpus (broker_local
   20|     labeled). Flooring a true-UTC file labeled broker_local silently mis-buckets
   21|     vs ParentCandleBuilder. Do not convert to true UTC before flooring.
   22|     """
   23|     epoch = int(ts.timestamp())
   24|     floored = epoch - (epoch % seconds)
   25|     return datetime.fromtimestamp(floored, tz=ts.tzinfo)

### inout.live_rail.bar_builder:BarBuilder._close_bar  (src/inout/live_rail/bar_builder.py:96-133)
   96|     def _close_bar(self) -> Optional[ClosedBar]:
   97|         if self._open is None or self._start is None:
   98|             return None
   99|         end = self._start + timedelta(seconds=self._tf)
  100|         close_px = float(self._close)
  101|         bid_px = float(self._bid if self._bid is not None else close_px)
  102|         ask_px = float(self._ask if self._ask is not None else close_px)
  103|         mid_px = float(self._mid if self._mid is not None else close_px)
  104|         spread = max(0.0, ask_px - bid_px)
  105|         extras = {
  106|             "mid": mid_px,
  107|             "spread_abs": spread,
  108|             "spread_bps": (10_000.0 * spread / mid_px) if mid_px > 0 else 0.0,
  109|             "bid_at_close": bid_px,
  110|             "ask_at_close": ask_px,
  111|         }
  112|         candle = Candle(
  113|             timestamp=self._start,
  114|             open=float(self._open),
  115|             high=float(self._high),
  116|             low=float(self._low),
  117|             close=close_px,
  118|             volume=float(self._vol),
  119|             index=self._index,
  120|         )
  121|         bar = ClosedBar(
  122|             candle=candle,
  123|             extras=extras,
  124|             symbol=self._symbol,
  125|             clock_basis=self._clock,
  126|             venue=self._venue,
  127|             n_ticks=self._n,
  128|             period_start=self._start,
  129|             period_end=end,
  130|         )
  131|         bar.validate()
  132|         self._index += 1
  133|         return bar

### core.ultron_live_adapter:UltronLiveAdapter.mark_to_market  (src/core/ultron_live_adapter.py:105-115)
  105|     def mark_to_market(self, symbol: str, last: float) -> None:
  106|         pos = self._state.positions.get(symbol)
  107|         if pos is None or pos.qty <= 0:
  108|             return
  109|         sl_dist = abs(pos.entry - pos.stop_loss)
  110|         if sl_dist <= 0:
  111|             return
  112|         signed = (last - pos.entry) * pos.direction
  113|         pos.unrealized_pct = 100.0 * signed / self._state.account_balance
  114|         self._state.equity = self._state.account_balance + signed * pos.qty
  115|         self._state.asof = datetime.now(timezone.utc)
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_rail_orchestrator:LiveRailOrchestrator._consume_bars  src/runtime/live_rail_orchestrator.py:254  `async def _consume_bars(self) -> None:`
- inout.live_rail.resilience:CircuitBreaker.is_open  src/inout/live_rail/resilience.py:47  `def is_open(self) -> bool:`
- inout.live_rail.bar_builder:BarBuilder._reset  src/inout/live_rail/bar_builder.py:48  `def _reset(self, period_start: Optional[datetime] = None) -> None:`
- inout.live_rail.types:NormalizedTick.mid  src/inout/live_rail/types.py:55  `def mid(self) -> float:`
TRIVIAL (omitted, <= 4 lines): BarBuilder.drop_in_progress

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.ticks[5], ?.validate[7], config_layer.crt_engine_v2.Candle, inout.live_rail.types.ClosedBar

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0297 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0297 (tier A) - root runtime.live_rail_orchestrator:LiveRailOrchestrator.run_bars
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveRailOrchestrator.run_bars -> LiveRailOrchestrator._consume_bars -> LiveRailOrchestrator._on_closed_bar -> LiveRailOrchestrator._audit -> _reject_record -> LiveRailFeeder.ready [i] -> UltronLiveAdapter.preflight [i] -> UltronLiveAdapter._roll_day
- Called from: agent.modes.pipeline_mode:_live_dry_run, runtime.live_rail_feeder:LiveRailFeeder.as_trade_data, runtime.live_rail_orchestrator:LiveRailOrchestrator.run_until_bar_queue_empty, runtime.live_rail_orchestrator:LiveRailOrchestrator.run_until_exhausted, scripts.live.run_live_rail:main
KNOWN (already recorded - do NOT re-report these):
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion

CODE (only these functions are under review; STUBS are context only)
### runtime.live_rail_orchestrator:LiveRailOrchestrator.run_bars  (src/runtime/live_rail_orchestrator.py:202-219)
  202|     async def run_bars(self, bars) -> int:
  203|         """Arm A: inject already-closed bars. No tick port, no BarBuilder.
  204| 
  205|         The consumer starts FIRST so ``ingest_closed_bar`` back-pressures on the
  206|         queue bound instead of dead-locking on a corpus larger than ``bar_maxsize``.
  207|         """
  208|         t_cons = asyncio.create_task(self._consume_bars())
  209|         try:
  210|             for bar in bars:
  211|                 await self.ingest_closed_bar(bar)
  212|             await self._bar_q.join()
  213|         finally:
  214|             t_cons.cancel()
  215|             try:
  216|                 await t_cons
  217|             except asyncio.CancelledError:
  218|                 pass
  219|         return 0

### runtime.live_rail_orchestrator:LiveRailOrchestrator._consume_bars  (src/runtime/live_rail_orchestrator.py:254-263)
  254|     async def _consume_bars(self) -> None:
  255|         try:
  256|             while not self._stop.is_set():
  257|                 bar: ClosedBar = await self._bar_q.get()
  258|                 try:
  259|                     await self._on_closed_bar(bar)
  260|                 finally:
  261|                     self._bar_q.task_done()
  262|         except asyncio.CancelledError:
  263|             raise

### runtime.live_rail_orchestrator:LiveRailOrchestrator._on_closed_bar  (src/runtime/live_rail_orchestrator.py:265-322)
  265|     async def _on_closed_bar(self, bar: ClosedBar) -> None:
  266|         cfg = self._ctx.cfg
  267|         self.closed_bars_seen += 1
  268|         feeder = self._ctx.feeder
  269|         feeder.push(bar)
  270|         # ready() runs FeaturePipeline — a raise here must NOT kill _consume_bars
  271|         # (that left bar_q.join() waiting forever on the paper TickDB drain).
  272|         try:
  273|             is_ready = feeder.ready()
  274|         except Exception as exc:
  275|             self._audit(_reject_record("FEEDER_REJECT", exc))
  276|             return
  277|         if not is_ready:
  278|             return
  279|         pre = self._ctx.risk.preflight(bar.symbol)
  280|         if pre["decision"] == "reject":
  281|             self._audit({"kind": "PREFLIGHT_REJECT", "reason": pre["risk_reason"]})
  282|             return
  283|         trade_data = feeder.as_trade_data(bar, self._ctx.risk.state())
  284|         self.process_attempts += 1
  285|         try:
  286|             result = self._ctx.hook.process(
  287|                 trade_data, gaussian_model=None, scaler=None,
  288|                 candle_idx=int(bar.candle.index), timeframe=cfg.timeframe,
  289|             )
  290|             self.process_calls += 1
  291|         except Exception as exc:
  292|             # NOT a feeder failure: as_trade_data already passed its 48-key check above.
  293|             # Collapsing both into one kind is what made an in-engine raise look like a
  294|             # feature-construction failure.
  295|             self._audit(_reject_record("ENGINE_ERROR", exc))
  296|             return
  297|         ultron = result.get("ultron") or {}
  298|         decision = str(ultron.get("decision", "")).lower()
  299|         plan = result.get("trade_plan") or {}
  300|         if (
  301|             decision == "approve"
  302|             and cfg.order_manager.enabled
  303|             and not cfg.hook_submit_orders
  304|             and cfg.order_venue is OrderVenue.PAPER
  305|         ):
  306|             if not cfg.dry_run and not cfg.auto_execute:
  307|                 self._audit({"kind": "HUMAN_GATE", "execution_id": plan.get("execution_id")})
  308|                 return
  309|             fill = await asyncio.to_thread(self._ctx.orders.submit, plan, ultron)
  310|             rec = {"kind": "FILL"}
  311|             rec.update(fill.__dict__)
  312|             self._audit(rec)
  313|             if fill.status == "FILLED":
  314|                 risk_pct = float(ultron.get("allowed_risk_pct", 0.0))
  315|                 pos = self._ctx.orders.to_position(plan, fill, risk_pct)
  316|                 self._ctx.risk.register_fill(pos, risk_pct)
  317|         else:
  318|             self._audit({
  319|                 "kind": "NO_ORDER",
  320|                 "decision": decision,
  321|                 "reason": ultron.get("risk_reason"),
  322|             })

### runtime.live_rail_orchestrator:_reject_record  (src/runtime/live_rail_orchestrator.py:29-45)
   29| def _reject_record(kind: str, exc: BaseException) -> dict[str, Any]:
   30|     """Audit record for a caught exception, naming where it was actually raised.
   31| 
   32|     ``raised_in`` is the deepest traceback frame, so an engine-side contract break
   33|     reports the module that broke it rather than the orchestrator that caught it.
   34|     """
   35|     tb = exc.__traceback__
   36|     raised_in = ""
   37|     while tb is not None:
   38|         raised_in = f"{tb.tb_frame.f_code.co_filename}:{tb.tb_lineno}"
   39|         tb = tb.tb_next
   40|     return {
   41|         "kind": kind,
   42|         "error": str(exc),
   43|         "error_type": type(exc).__name__,
   44|         "raised_in": raised_in,
   45|     }

### core.ultron_live_adapter:UltronLiveAdapter.preflight  (src/core/ultron_live_adapter.py:80-103)
   80|     def preflight(self, symbol: str) -> dict[str, Any]:
   81|         """READ-ONLY. Does not call evaluate() (Check 4 writes the KS file)."""
   82|         self._roll_day()
   83|         if self._gate.is_tripped():
   84|             logger.warning("UltronLiveAdapter.preflight REJECT kill_switch_active")
   85|             return {
   86|                 "decision": "reject",
   87|                 "risk_reason": "kill_switch_active",
   88|                 "final_position_size": 0.0,
   89|             }
   90|         max_trades = int(self._gate.config["max_trades_per_day"])
   91|         if self._state.trades_today >= max_trades:
   92|             return {
   93|                 "decision": "reject",
   94|                 "risk_reason": "daily_limit",
   95|                 "final_position_size": 0.0,
   96|             }
   97|         if symbol in self._state.positions:
   98|             return {
   99|                 "decision": "reject",
  100|                 "risk_reason": "position_already_open",
  101|                 "final_position_size": 0.0,
  102|             }
  103|         return {"decision": "pass", "risk_reason": "ok"}

### core.ultron_live_adapter:UltronLiveAdapter._roll_day  (src/core/ultron_live_adapter.py:69-78)
   69|     def _roll_day(self) -> None:
   70|         today = datetime.now(timezone.utc).date()
   71|         if self._day is None:
   72|             self._day = today
   73|             return
   74|         if self._day == today:
   75|             return
   76|         self._state.trades_today = 0
   77|         self._state.daily_loss_pct = 0.0
   78|         self._day = today
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_rail_orchestrator:LiveRailOrchestrator.ingest_closed_bar  src/runtime/live_rail_orchestrator.py:173  `async def ingest_closed_bar(self, bar: ClosedBar) -> None:`
- runtime.live_rail_feeder:LiveRailFeeder.as_trade_data  src/runtime/live_rail_feeder.py:142  `def as_trade_data(`
- live.order_manager:OrderManager.to_position  src/live/order_manager.py:126  `def to_position(`
- core.ultron_live_adapter:UltronLiveAdapter.register_fill  src/core/ultron_live_adapter.py:117  `def register_fill(self, pos: LivePosition, allowed_risk_pct: float) -> None:`
- runtime.live_rail_feeder:LiveRailFeeder._ensure_features  src/runtime/live_rail_feeder.py:199  `def _ensure_features(self) -> None:`
TRIVIAL (omitted, <= 4 lines): LiveRailOrchestrator._audit, LiveRailFeeder.ready

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.is_tripped[2], ?.process[4], ?.push[6], ?.state[4]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0298 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0298 (tier A) - root runtime.parent_crt_feed:ParentCRTFeed.__init__
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentCRTFeed.__init__ -> ParentCRTTrack.__init__
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-078: HTFState + ObjectiveStatus exist as a second parent-CRT dimension; objective activation gate is OFF
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 

CODE (only these functions are under review; STUBS are context only)
### runtime.parent_crt_feed:ParentCRTFeed.__init__  (src/runtime/parent_crt_feed.py:62-76)
   62|     def __init__(self, rule: str, thresholds: HTFStateThresholds, calendar=None) -> None:
   63|         if rule not in SUPPORTED_RULES:
   64|             raise ValueError(
   65|                 f"ParentCRTFeed: unsupported parent timeframe {rule!r} "
   66|                 f"(expected one of {sorted(SUPPORTED_RULES)})"
   67|             )
   68|         self._rule = rule
   69|         self._thresholds = thresholds
   70|         # CH-corpus-clock-contract-v1: candles arrive on canonical UTC; `calendar` is the
   71|         # instrument's market calendar (None = UTC grid, for constructed data).
   72|         self._builder = ParentCandleBuilder(rule, keep=3, calendar=calendar)
   73|         self._track = ParentCRTTrack()
   74|         self._prev_parent = None
   75|         self._htf_state = HTFState.UNKNOWN
   76|         self._objective = Objective(ObjectiveStatus.NONE, Direction.NONE)
STUBS (callees outside this flow - signature + first docstring line only)
- features.parent_candle:ParentCandleBuilder.__init__  src/features/parent_candle.py:70  `def __init__(self, rule: str, keep: int = 1, calendar=None):`
TRIVIAL (omitted, <= 4 lines): ParentCRTTrack.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.htf_state.Objective

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.

