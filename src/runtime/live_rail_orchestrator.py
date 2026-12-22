"""F-073 repair: missing caller of HookedLiveEngine.process. Paper TickDB only."""
from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from config_layer.production_config import get_prod_section
from core.position_sizing import (AccountRules, NetTargetPolicy, require_tp2_final,
                                  tp1_fraction_from_execution_planner)
from core.ultron_live_adapter import UltronLiveAdapter
from core.ultron_risk_gate import UltronRiskGate
from engines.live_engine import LiveEngineConfig
from inout.live_rail.bar_builder import BarBuilder
from inout.live_rail.config import LiveRailConfig
from inout.live_rail.factory import build_port
from inout.live_rail.resilience import CircuitBreaker, ReconnectPolicy
from inout.live_rail.types import CandlePort, ClosedBar, DataVenue, MarketDataPort, OrderVenue
from live.order_manager import OrderManager, PaperVenueExecutor
from runtime.live_engine_hook import HookedLiveEngine
from runtime.live_rail_feeder import LiveRailFeeder
from utils.logging_config import get_flow_logger

logger = get_flow_logger("LIVE_RAIL")


def _reject_record(kind: str, exc: BaseException) -> dict[str, Any]:
    """Audit record for a caught exception, naming where it was actually raised.

    ``raised_in`` is the deepest traceback frame, so an engine-side contract break
    reports the module that broke it rather than the orchestrator that caught it.
    """
    tb = exc.__traceback__
    raised_in = ""
    while tb is not None:
        raised_in = f"{tb.tb_frame.f_code.co_filename}:{tb.tb_lineno}"
        tb = tb.tb_next
    return {
        "kind": kind,
        "error": str(exc),
        "error_type": type(exc).__name__,
        "raised_in": raised_in,
    }

_REPORT_PATH = Path("logs") / "live_rail.jsonl"


def build_crt_shadow_if_configured(symbol: str):
    """The feeder's shadow CRT engine when `execution_planner.live_sl_anchor` is
    `crt_engine_stop`, else None (legacy `current_bar`: no shadow, feeder unchanged).
    Strict read: a config without the key raises (§6.5)."""
    from config_layer.strict_config import require as _req
    from runtime.live_engine_hook import LIVE_SL_ANCHORS

    anchor = _req(get_prod_section("execution_planner"), "live_sl_anchor",
                  section_name="execution_planner", consumer="LiveRailOrchestrator")
    if anchor not in LIVE_SL_ANCHORS:
        raise ValueError(
            f"execution_planner.live_sl_anchor={anchor!r} must be one of {LIVE_SL_ANCHORS}")
    if anchor != "crt_engine_stop":
        return None
    from runtime.crt_bar_driver import CRTShadowEngine
    return CRTShadowEngine.from_prod_config(symbol)


@dataclass
class LiveRailContext:
    """DI for the orchestrator. Not the documented-but-absent LiveEngineContext."""

    cfg: LiveRailConfig
    port: Optional[MarketDataPort | CandlePort]
    bars: BarBuilder
    risk: UltronLiveAdapter
    orders: OrderManager
    hook: HookedLiveEngine
    breaker: CircuitBreaker
    ultron: UltronRiskGate
    feeder: LiveRailFeeder
    strategy: Any = None  # injected legacy fixtures may still exercise the old hook in isolation


@dataclass(frozen=True)
class PaperSettlement:
    """Externally priced paper outcome, not an automatic SL/TP simulator.

    ``source_ref`` identifies the caller's outcome evidence. Monetary values are
    explicitly INR; daily_loss_pct is cumulative percentage points for today.
    Neither field is a verified economic claim merely because it is supplied here.
    """

    execution_id: str
    symbol: str
    realized_pnl_inr: float
    daily_loss_pct: float
    source_ref: str


class LiveRailOrchestrator:
    """Missing F-073 caller. Does not replace EngineRunner. Does not size."""

    def __init__(self, ctx: LiveRailContext, *, report_path: Path | None = None) -> None:
        if ctx.feeder is None:
            raise TypeError("LiveRailContext.feeder is required (no hasattr fallback)")
        self._ctx = ctx
        self._tick_q: asyncio.Queue = asyncio.Queue(maxsize=ctx.cfg.queues.tick_maxsize)
        self._bar_q: asyncio.Queue = asyncio.Queue(maxsize=ctx.cfg.queues.bar_maxsize)
        self._stop = asyncio.Event()
        self._report_path = Path(report_path) if report_path is not None else _REPORT_PATH
        self.closed_bars_seen = 0
        # process_attempts increments BEFORE hook.process(); process_calls only on return.
        # Keeping them separate is what distinguishes "never reached" from "raised inside".
        self.process_attempts = 0
        self.process_calls = 0
        self._settlement_lock = asyncio.Lock()
        self._settlements: dict[str, tuple[PaperSettlement, dict, bool]] = {}
        self._strategy_open: dict[str, Any] = {}
        self._strategy_balance = (None if ctx.strategy is None else ctx.strategy.runner.cfg.initial_capital)
        self._strategy_halted = False
        self._phase: Optional[str] = None  # candle ports only: "history" | "live"

    @classmethod
    def from_config(
        cls,
        cfg: LiveRailConfig,
        *,
        report_path: Path | None = None,
        port: Optional[MarketDataPort] = None,
    ) -> "LiveRailOrchestrator":
        """``port`` overrides the configured venue (file-backed replay ports only).

        It exists so a certification run can substitute a historical-corpus port
        without a caller reaching into the private context.
        """
        cfg.assert_safe_to_start()
        if cfg.hook_submit_orders:
            raise RuntimeError("independent planner submission is disabled; use the shared strategy boundary")
        if not cfg.enabled:
            raise RuntimeError("live_rail.enabled=false — refuse to start")
        if not cfg.dry_run or not cfg.order_manager.enabled:
            raise RuntimeError("aligned strategy requires enabled dry-run paper order management")
        if os.environ.get("LIVE_ENGINE_ENABLED", "0") != "1":
            raise RuntimeError(
                "LIVE_ENGINE_ENABLED is not '1' — refuse to start "
                "(fail-closed; matches LiveEngineConfig.from_env)"
            )
        policy = ReconnectPolicy(
            base_delay_s=cfg.reconnect.base_delay_s,
            max_delay_s=cfg.reconnect.max_delay_s,
            max_attempts=cfg.reconnect.max_attempts,
        )
        breaker = CircuitBreaker(fail_count_disable=cfg.reconnect.fail_count_disable)
        if port is None:
            port = build_port(cfg, breaker, policy)
        # D11 (2026-09-30): sizing bridge context -- same declared instrument_specs +
        # deposit-currency rate live_engine_hook's construction site uses, so this
        # paper-rail gate and the main live hook can never disagree in units.
        ultron = UltronRiskGate(
            get_prod_section("ultron_risk_gate"),
            instrument_specs=get_prod_section("instrument_specs"),
            usd_inr_rate=float(get_prod_section("capital_management")["usd_to_inr_rate"]),
            tp1_fraction=tp1_fraction_from_execution_planner(
                get_prod_section("execution_planner"), consumer="live_rail_orchestrator",
            ),
            # User account rules 2026-10-17: min net target on the completed trade (TP1 part + runner at TP2, 2026-10-29) (None = declared off).
            net_target_policy=NetTargetPolicy.from_capital_management(
                get_prod_section("capital_management"), consumer="live_rail_orchestrator",
            ),
            # Account rules (user 2026-10-21): selected account's stop budget sizes the trade.
            account_rules=AccountRules.from_capital_management(
                get_prod_section("capital_management"), consumer="live_rail_orchestrator",
            ),
        )
        feeder = LiveRailFeeder(symbol=cfg.symbol, timeframe=cfg.timeframe)
        from runtime.strategy_order_boundary import BacktestOrderSession
        strategy = BacktestOrderSession.from_prod_config(
            cfg.symbol, cfg.timeframe, feeder.install_strategy_features)
        risk = UltronLiveAdapter(ultron, paper_balance=strategy.runner.cfg.initial_capital)
        if cfg.order_venue is not OrderVenue.PAPER:
            raise RuntimeError("factory refused non-paper order_venue")
        orders = OrderManager(
            PaperVenueExecutor(),
            dry_run=cfg.dry_run,
            fill_timeout_s=cfg.order_manager.fill_timeout_s,
            allow_partial=cfg.order_manager.allow_partial,
            tp1_partial=require_tp2_final(get_prod_section("execution_planner"),
                                          consumer="live_rail_orchestrator"),
            allow_lot_clamp=cfg.order_manager.allow_lot_clamp,
        )
        hook = HookedLiveEngine(
            LiveEngineConfig(enabled=False),
            hook_submit_orders=cfg.hook_submit_orders,
            ultron_gate=ultron,
        )
        ctx = LiveRailContext(
            cfg=cfg,
            port=port,
            bars=BarBuilder(cfg),
            risk=risk,
            orders=orders,
            hook=hook,
            breaker=breaker,
            ultron=ultron,
            feeder=feeder,
            strategy=strategy,
        )
        return cls(ctx, report_path=report_path)

    @classmethod
    def from_prod_config(cls) -> "LiveRailOrchestrator":
        return cls.from_config(LiveRailConfig.from_prod_config())

    async def ingest_closed_bar(self, bar: ClosedBar) -> None:
        bar.validate()
        await self._bar_q.put(bar)

    async def run_until_exhausted(self) -> int:
        if self._ctx.port is None:
            raise RuntimeError("run_until_exhausted requires a tick port")
        if isinstance(self._ctx.port, CandlePort):
            raise RuntimeError("run_until_exhausted requires a tick port; use run_candles for closed candles")
        await self._ctx.port.start()
        try:
            t_pump = asyncio.create_task(self._pump_ticks())
            t_bars = asyncio.create_task(self._pump_bars())
            t_cons = asyncio.create_task(self._consume_bars())
            await t_pump
            await self._tick_q.join()
            t_bars.cancel()
            try:
                await t_bars
            except asyncio.CancelledError:
                pass
            await self._bar_q.join()
            t_cons.cancel()
            try:
                await t_cons
            except asyncio.CancelledError:
                pass
            return 0
        finally:
            await self._ctx.port.stop()

    async def run_candles(self) -> int:
        """Forward paper run from a closed-candle port. Runs until stopped, 1 = halted.

        Every audit record carries ``phase``: "live" when the bar was handled within
        ``max_live_lag_seconds`` of its close, else "history" (warmup and late catch-up).
        Only "live" records are forward evidence.
        """
        port = self._ctx.port
        if not isinstance(port, CandlePort):
            raise RuntimeError("run_candles requires a closed-candle port (data_venue=mt5_candles)")
        self._require_entries_enabled()
        max_lag = self._ctx.cfg.mt5_candles.max_live_lag_seconds
        await port.start()
        try:
            async for bar in port.bars():
                lag = (datetime.now(timezone.utc) - bar.period_end).total_seconds()
                phase = "live" if lag <= max_lag else "history"
                if phase == "live" and self._phase != "live":
                    self._phase = phase
                    self._audit({"kind": "LIVE_CANDLES", "bar_timestamp": bar.period_start,
                                 "bars_before": self.closed_bars_seen})
                self._phase = phase
                await self._on_closed_bar(bar)
                if self._strategy_halted:
                    return 1
                if phase == "live":
                    logger.info("LIVE_RAIL: candle %s close=%.5f open_trades=%d",
                                bar.period_start, bar.candle.close, len(self._strategy_open))
            return 0
        finally:
            await port.stop()

    @staticmethod
    def _require_entries_enabled() -> None:
        """Refuse up front: an uninitialised or tripped switch halts the run at its first fill."""
        from uat.safety_state import status
        state = status()
        if not state["ok"] or not state["initialized"] or state["tripped"]:
            raise RuntimeError(
                "kill switch is not initialised, or is tripped — set it in the control panel first"
            )

    async def run_bars(self, bars) -> int:
        """Arm A: inject already-closed bars. No tick port, no BarBuilder.

        The consumer starts FIRST so ``ingest_closed_bar`` back-pressures on the
        queue bound instead of dead-locking on a corpus larger than ``bar_maxsize``.
        """
        t_cons = asyncio.create_task(self._consume_bars())
        try:
            for bar in bars:
                await self.ingest_closed_bar(bar)
            await self._bar_q.join()
        finally:
            t_cons.cancel()
            try:
                await t_cons
            except asyncio.CancelledError:
                pass
        return 0

    async def run_until_bar_queue_empty(self) -> int:
        """Alternative B helper: consume ingest_closed_bar items then stop."""
        t_cons = asyncio.create_task(self._consume_bars())
        await self._bar_q.join()
        t_cons.cancel()
        try:
            await t_cons
        except asyncio.CancelledError:
            pass
        return 0

    async def settle_paper_trade(self, outcome: PaperSettlement) -> dict[str, Any]:
        """Confirm close, release risk and journal one identified paper outcome.

        Identical retries are idempotent within this process. If the final audit
        write fails, retry writes that record without closing or booking twice.
        This API is not restart recovery and does not infer market exit prices.
        """
        if self._ctx.strategy is not None:
            raise RuntimeError("aligned paper closes come from the canonical strategy walk, not external settlement")
        cfg = self._ctx.cfg
        if cfg.order_venue is not OrderVenue.PAPER or not cfg.dry_run or cfg.hook_submit_orders:
            raise RuntimeError("settlement requires paper dry_run with hook submission disabled")
        if not outcome.execution_id.strip() or not outcome.symbol.strip() or not outcome.source_ref.strip():
            raise ValueError("settlement requires execution_id, symbol and source_ref")
        async with self._settlement_lock:
            previous = self._settlements.get(outcome.execution_id)
            if previous is not None:
                receipt, record, audited = previous
                if receipt != outcome:
                    raise ValueError("conflicting settlement for execution_id")
                if not audited:
                    self._audit(dict(record))
                    self._settlements[outcome.execution_id] = (receipt, record, True)
                return dict(record)
            fill = self._ctx.orders.working_fill(outcome.execution_id)
            state = self._ctx.risk.state()
            pos = state.positions.get(outcome.symbol)
            if (fill.symbol != outcome.symbol or pos is None or pos.ticket != fill.ticket
                    or pos.qty != fill.filled_qty or pos.execution_id != outcome.execution_id):
                raise ValueError("settlement fill/position identity mismatch")
            self._ctx.risk.validate_close(outcome.symbol, outcome.realized_pnl_inr, outcome.daily_loss_pct)
            # Paper close is synchronous: no cancellation point may split the
            # confirmed venue close from the bookkeeping and retry receipt.
            if not self._ctx.orders.close(outcome.execution_id):
                self._audit({"kind": "CLOSE_REJECT", "execution_id": outcome.execution_id, "symbol": outcome.symbol})
                raise RuntimeError("paper venue refused close; position retained")
            self._ctx.risk.register_close(outcome.symbol, outcome.realized_pnl_inr, outcome.daily_loss_pct)
            record = {
                "kind": "TRADE_CLOSED",
                "execution_id": outcome.execution_id,
                "symbol": outcome.symbol,
                "ticket": fill.ticket,
                "realized_pnl_inr": outcome.realized_pnl_inr,
                "daily_loss_pct": state.daily_loss_pct,
                "account_balance_inr": state.account_balance,
                "source_ref": outcome.source_ref,
                "basis": "externally_supplied_paper_settlement",
                "economic_claims_allowed": False,
                "ts": datetime.now(timezone.utc).isoformat(),
            }
            self._settlements[outcome.execution_id] = (outcome, record, False)
            self._audit(dict(record))
            self._settlements[outcome.execution_id] = (outcome, record, True)
            return dict(record)

    def paper_report(self) -> dict[str, Any]:
        """Current session evidence, including unclosed exposure and audit retries."""
        if self._ctx.strategy is not None:
            return {
                "basis": "canonical_strategy_modelled_paper",
                "economic_claims_allowed": False,
                "account_balance_inr": self._strategy_balance,
                "open_execution_ids": sorted(self._strategy_open),
                "requires_reconciliation": self._strategy_halted,
                "closed_bars_seen": self.closed_bars_seen,
            }
        state = self._ctx.risk.state()
        return {
            "closed_bars": self.closed_bars_seen,
            "process_attempts": self.process_attempts,
            "process_calls": self.process_calls,
            "audit_counts": summarize_audit(self._report_path),
            "account_balance_inr": state.account_balance,
            "realized_pnl_inr": state.realized_pnl,
            "open_positions": state.open_positions,
            "total_open_risk_pct": state.total_open_risk_pct,
            "pending_settlement_audits": [key for key, (_, _, audited) in self._settlements.items() if not audited],
            "settlement_basis": "externally_supplied_paper_settlement",
            "economic_claims_allowed": False,
        }

    async def _pump_ticks(self) -> None:
        assert self._ctx.port is not None
        async for tick in self._ctx.port.ticks():
            if self._stop.is_set() or self._ctx.breaker.is_open():
                return
            await self._tick_q.put(tick)

    async def _pump_bars(self) -> None:
        try:
            while not self._stop.is_set():
                tick = await self._tick_q.get()
                try:
                    closed = self._ctx.bars.on_tick(tick)
                    self._ctx.risk.mark_to_market(tick.symbol, tick.last)
                    if closed is not None:
                        await self._bar_q.put(closed)
                finally:
                    self._tick_q.task_done()
        except asyncio.CancelledError:
            self._ctx.bars.drop_in_progress()
            raise

    async def _consume_bars(self) -> None:
        try:
            while not self._stop.is_set():
                bar: ClosedBar = await self._bar_q.get()
                try:
                    await self._on_closed_bar(bar)
                finally:
                    self._bar_q.task_done()
        except asyncio.CancelledError:
            raise

    async def _on_closed_bar(self, bar: ClosedBar) -> None:
        if self._ctx.strategy is not None:
            await self._on_strategy_bar(bar)
            return
        cfg = self._ctx.cfg
        self.closed_bars_seen += 1
        feeder = self._ctx.feeder
        feeder.push(bar)
        # ready() runs FeaturePipeline — a raise here must NOT kill _consume_bars
        # (that left bar_q.join() waiting forever on the paper TickDB drain).
        try:
            is_ready = feeder.ready()
        except Exception as exc:
            self._audit(_reject_record("FEEDER_REJECT", exc))
            return
        if not is_ready:
            return
        if any(not audited for _, _, audited in self._settlements.values()):
            # Do not admit new risk while the preceding outcome is unjournaled.
            # The failed audit sink must not be called again from the bar drain.
            logger.error("LIVE_RAIL: entry blocked by pending settlement audit")
            return
        pre = self._ctx.risk.preflight(bar.symbol)
        if pre["decision"] == "reject":
            self._audit({"kind": "PREFLIGHT_REJECT", "reason": pre["risk_reason"]})
            return
        trade_data = feeder.as_trade_data(bar, self._ctx.risk.state())
        self.process_attempts += 1
        try:
            result = self._ctx.hook.process(
                trade_data, gaussian_model=None, scaler=None,
                candle_idx=int(bar.candle.index), timeframe=cfg.timeframe,
            )
            self.process_calls += 1
        except Exception as exc:
            # NOT a feeder failure: as_trade_data already passed its 48-key check above.
            # Collapsing both into one kind is what made an in-engine raise look like a
            # feature-construction failure.
            self._audit(_reject_record("ENGINE_ERROR", exc))
            return
        ultron = result.get("ultron") or {}
        decision = str(ultron.get("decision", "")).lower()
        plan = result.get("trade_plan") or {}
        if (
            decision == "approve"
            and not result.get("ks_blocked", False)
            and cfg.order_manager.enabled
            and not cfg.hook_submit_orders
            and cfg.order_venue is OrderVenue.PAPER
        ):
            if not cfg.dry_run and not cfg.auto_execute:
                self._audit({"kind": "HUMAN_GATE", "execution_id": plan.get("execution_id")})
                return
            fill = await asyncio.to_thread(self._ctx.orders.submit, plan, ultron)
            rec = {"kind": "FILL"}
            rec.update(fill.__dict__)
            self._audit(rec)
            if fill.status == "FILLED":
                risk_pct = float(ultron.get("allowed_risk_pct", 0.0))
                pos = self._ctx.orders.to_position(plan, fill, risk_pct)
                self._ctx.risk.register_fill(pos, risk_pct)
        else:
            self._audit({
                "kind": "NO_ORDER",
                "decision": decision,
                "reason": ultron.get("risk_reason"),
            })

    async def _on_strategy_bar(self, bar: ClosedBar) -> None:
        """Strategy decisions are already admitted/sized; only venue I/O lives here.

        Paper fills and closes model the canonical walk. They are never broker
        observations. Any failed send/close/audit halts progression for reconciliation.
        """
        if self._strategy_halted:
            return
        ctx = self._ctx
        self.closed_bars_seen += 1
        try:
            bar.validate()
            if (bar.symbol != ctx.cfg.symbol or bar.candle.timestamp != bar.period_start
                    or (bar.period_end - bar.period_start).total_seconds() != ctx.cfg.timeframe_seconds):
                raise ValueError("closed candle identity/timeframe does not match the live strategy")
            ctx.feeder.push(bar)  # warmup bars must also reach the CRT/parent clocks
            step = ctx.strategy.push(bar.candle)
            self._strategy_balance = step.balance
            self.process_attempts += 1
            self.process_calls += 1
            for closed in step.closed:
                if closed.trade_id not in self._strategy_open:
                    raise RuntimeError("strategy close has no acknowledged paper fill")
                if not ctx.orders.close(closed.trade_id):
                    raise RuntimeError("strategy venue close requires reconciliation")
                ctx.risk.register_model_close(closed, initial_capital=ctx.strategy.runner.cfg.initial_capital)
                del self._strategy_open[closed.trade_id]
                self._audit({"kind": "STRATEGY_CLOSE", "execution_id": closed.trade_id,
                             "exit_reason": closed.exit_reason, "closed_at": closed.closed_at,
                             "basis": "canonical_strategy_modelled_paper"})
            if step.order is not None:
                if (not ctx.cfg.dry_run or ctx.cfg.order_venue is not OrderVenue.PAPER
                        or not ctx.cfg.order_manager.enabled or ctx.cfg.hook_submit_orders):
                    raise RuntimeError("aligned strategy requires enabled, exclusive dry-run paper execution")
                plan = step.order
                safety = ctx.risk.preflight(plan["symbol"], event_time=step.timestamp,
                                             risk_pct=plan["risk_percent"])
                if safety["decision"] == "reject":
                    raise RuntimeError("operational entry safeguard: " + safety["risk_reason"])
                # Size is the already-admitted canonical journal size. No second
                # planner, Ultron sizing or ATR/target recomputation at this boundary.
                fill = ctx.orders.submit(plan, {
                    "decision": "approve", "final_position_size": plan["position_size"]})
                if fill.status != "FILLED" or fill.filled_qty != plan["position_size"]:
                    raise RuntimeError("strategy venue fill requires reconciliation: " + fill.reason)
                self._strategy_open[fill.execution_id] = fill
                ctx.risk.register_fill(ctx.orders.to_position(plan, fill, plan["risk_percent"]),
                                       plan["risk_percent"])
                self._audit({"kind": "STRATEGY_FILL", "plan": plan, "fill": fill.__dict__,
                             "basis": "canonical_strategy_modelled_paper"})
            for rejected in step.rejected:
                self._audit({"kind": "STRATEGY_REJECT", "reason": rejected.reason,
                             "bar_timestamp": step.timestamp})
            if step.order is not None or step.closed:
                ctx.strategy.acknowledge(accepted=True)
        except Exception as exc:
            self._strategy_halted = True
            try:
                self._audit(_reject_record("STRATEGY_RECONCILIATION_REQUIRED", exc))
            except Exception as audit_exc:
                # Keep draining the queue while halted: a broken audit sink must
                # not kill the consumer and leave bar_q.join() waiting forever.
                logger.error("STRATEGY_RECONCILIATION_REQUIRED: %s; audit unavailable: %s", exc, audit_exc)

    def _audit(self, rec: dict[str, Any]) -> None:
        rec.setdefault("ts", datetime.now(timezone.utc).isoformat())
        if self._phase is not None:
            rec.setdefault("phase", self._phase)
        self._report_path.parent.mkdir(parents=True, exist_ok=True)
        with self._report_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, default=str) + "\n")


def summarize_audit(report_path: Path) -> dict[str, int]:
    """Tally audit records by kind. Reporting only -- no decision reads this."""
    counts: dict[str, int] = {}
    if not report_path.is_file():
        return counts
    with report_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            kind = str(json.loads(line).get("kind", "UNKNOWN"))
            counts[kind] = counts.get(kind, 0) + 1
    return counts
