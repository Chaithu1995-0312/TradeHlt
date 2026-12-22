"""Closed M15 candles from a running MetaTrader 5 terminal. Read-only: no order path.

The port keeps only the calls named in ``ReadOnlyTerminal``, so it holds no
reference through which an order could be sent. Orders stay with the paper executor the
orchestrator builds.

Clock: MT5 stamps bars on the broker's server clock, not UTC (F-066). Every bar is converted
once, through the configured clock named by ``live_rail.mt5_candles.clock_id``.

A bar is closed only when the terminal already shows a newer one. The last bar before a
market break is therefore emitted when trading resumes.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, AsyncIterator, Optional

from config_layer.crt_engine_v2 import Candle
from data_ingestion.clock_contract import ClockDef, to_utc_scalar
from data_ingestion.clock_registry import load_clocks
from inout.live_rail.config import LiveRailConfig
from inout.live_rail.resilience import CircuitBreaker, ReconnectPolicy
from inout.live_rail.types import ClockBasis, ClosedBar, VenueName
from inout.mt5_candle_fetcher import MT5CandleFetcher
from utils.logging_config import get_flow_logger

logger = get_flow_logger("LIVE_RAIL")

try:
    import MetaTrader5 as _mt5  # type: ignore
except Exception:  # pragma: no cover - exercised only when the wheel is absent
    _mt5 = None  # type: ignore[assignment]

_READ_CALLS = (
    "initialize", "shutdown", "last_error", "account_info",
    "symbol_select", "symbol_info", "copy_rates_from_pos",
)


class MT5ReadError(RuntimeError):
    """The terminal did not answer a read. Retried with backoff."""


class ReadOnlyTerminal:
    """The MetaTrader5 calls this port may make. Anything else, order_send included, is absent."""

    __slots__ = _READ_CALLS + ("TIMEFRAME_M15",)

    def __init__(self, module: Any) -> None:
        for name in self.__slots__:
            setattr(self, name, getattr(module, name))


class MT5CandlePort:
    """Yields the configured history first, then each new bar as it closes."""

    name = VenueName.MT5_CANDLES

    def __init__(
        self,
        cfg: LiveRailConfig,
        breaker: CircuitBreaker,
        policy: ReconnectPolicy,
        *,
        terminal: Optional[ReadOnlyTerminal] = None,
    ) -> None:
        if cfg.mt5_candles is None:
            raise RuntimeError("MT5CandlePort: live_rail.mt5_candles section missing")
        if cfg.clock_basis is not ClockBasis.UTC_CORRECTED:
            raise RuntimeError(
                "MT5CandlePort: clock_basis must be utc_corrected — bars are converted to UTC here"
            )
        self._cfg = cfg
        self._mt5_cfg = cfg.mt5_candles
        self._breaker = breaker
        self._policy = policy
        self._terminal = terminal
        self._clock: Optional[ClockDef] = None
        self._digits: Optional[int] = None
        self._running = False

    async def start(self) -> None:
        if self._terminal is None:
            if _mt5 is None:
                raise RuntimeError(
                    "MT5CandlePort: MetaTrader5 package not installed. Run: pip install MetaTrader5"
                )
            self._terminal = ReadOnlyTerminal(_mt5)
        clocks = load_clocks()
        if self._mt5_cfg.clock_id not in clocks:
            raise RuntimeError(
                f"MT5CandlePort: clock_id {self._mt5_cfg.clock_id!r} is not a configured clock "
                f"(configured: {sorted(clocks)})"
            )
        self._clock = clocks[self._mt5_cfg.clock_id]
        self._connect()
        self._running = True

    async def stop(self) -> None:
        self._running = False
        if self._terminal is not None:
            self._terminal.shutdown()

    def quote(self) -> Optional[tuple[float, float]]:
        """The terminal's current (bid, ask), read only. None when it has no usable quote."""
        info = self._terminal.symbol_info(self._mt5_cfg.broker_symbol) if self._terminal else None
        if info is None or not 0 < info.bid <= info.ask:
            return None
        return float(info.bid), float(info.ask)

    async def bars(self) -> AsyncIterator[ClosedBar]:
        last_epoch: Optional[int] = None
        index = attempt = 0
        while self._running:
            if self._breaker.is_open():
                raise RuntimeError("MT5CandlePort: circuit open — fail-closed")
            try:
                if attempt:
                    self._connect()
                rates = self._closed_rates()
            except MT5ReadError as exc:
                logger.warning("LIVE_RAIL: MT5 read failed: %s", exc)
                self._breaker.record_failure()
                await self._policy.sleep(attempt)
                attempt += 1
                continue
            attempt = 0
            self._breaker.record_success()
            epochs = [int(r["time"]) for r in rates]
            if last_epoch is not None and last_epoch not in epochs:
                raise RuntimeError(
                    "MT5CandlePort: candles are missing since the last one read "
                    f"(more than {self._mt5_cfg.history_bars} bars, or history changed) — restart the run"
                )
            for epoch, rate in zip(epochs, rates):
                if last_epoch is not None and epoch <= last_epoch:
                    continue
                yield self._to_bar(rate, index)
                last_epoch = epoch
                index += 1
            await asyncio.sleep(self._mt5_cfg.poll_seconds)

    def _connect(self) -> None:
        t = self._terminal
        assert t is not None and self._clock is not None
        if not t.initialize():
            raise MT5ReadError(
                f"initialize() failed: {t.last_error()}. Is MetaTrader 5 running and logged in?"
            )
        account = t.account_info()
        if account is None:
            raise MT5ReadError(f"no logged-in account: {t.last_error()}")
        if self._clock.server and account.server != self._clock.server:
            raise RuntimeError(
                f"MT5CandlePort: terminal is on server {account.server!r} but clock "
                f"{self._clock.clock_id!r} was reviewed for {self._clock.server!r}. "
                "Another broker can use another clock — refuse."
            )
        symbol = self._mt5_cfg.broker_symbol
        if not t.symbol_select(symbol, True):
            raise MT5ReadError(f"symbol_select({symbol!r}) failed: {t.last_error()}")
        info = t.symbol_info(symbol)
        if info is None:
            raise MT5ReadError(f"symbol_info({symbol!r}) failed: {t.last_error()}")
        self._digits = int(info.digits)

    def _closed_rates(self) -> list[Any]:
        t = self._terminal
        assert t is not None
        want = self._mt5_cfg.history_bars + 1  # plus the bar still forming
        rates = t.copy_rates_from_pos(self._mt5_cfg.broker_symbol, t.TIMEFRAME_M15, 0, want)
        if rates is None or len(rates) < want:
            got = 0 if rates is None else len(rates)
            raise MT5ReadError(f"asked for {want} candles, got {got}: {t.last_error()}")
        closed = list(rates[:-1])
        epochs = [int(r["time"]) for r in rates]
        if any(b <= a for a, b in zip(epochs, epochs[1:])):
            raise MT5ReadError("candles are not in time order")
        return closed

    def _to_bar(self, rate: Any, index: int) -> ClosedBar:
        assert self._clock is not None
        server_wall = datetime.fromtimestamp(int(rate["time"]), tz=timezone.utc).replace(tzinfo=None)
        start = to_utc_scalar(server_wall, self._clock).replace(tzinfo=timezone.utc)
        end = start + timedelta(seconds=self._cfg.timeframe_seconds)
        ahead = (end - datetime.now(timezone.utc)).total_seconds()
        if ahead > self._mt5_cfg.max_live_lag_seconds:
            raise RuntimeError(
                f"MT5CandlePort: a closed candle ends {ahead:.0f}s in the future — "
                f"clock {self._clock.clock_id!r} or this computer's clock is wrong"
            )
        px = MT5CandleFetcher._px
        bar = ClosedBar(
            candle=Candle(
                timestamp=start,
                open=px(rate["open"], self._digits),
                high=px(rate["high"], self._digits),
                low=px(rate["low"], self._digits),
                close=px(rate["close"], self._digits),
                volume=float(int(rate["tick_volume"])),
                index=index,
            ),
            extras={},
            symbol=self._cfg.symbol,
            clock_basis=ClockBasis.UTC_CORRECTED,
            venue=VenueName.MT5_CANDLES,
            n_ticks=0,          # native candle, not aggregated here
            period_start=start,
            period_end=end,
        )
        bar.validate()
        return bar
