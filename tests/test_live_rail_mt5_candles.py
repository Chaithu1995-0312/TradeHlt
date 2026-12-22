"""MT5 closed-candle port: read-only, broker clock converted once, paper run fails closed."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

import inout.live_rail.mt5_candle_port as port_mod
from data_ingestion.clock_contract import from_utc_scalar
from data_ingestion.clock_registry import declare_in_process, load_clocks
from inout.live_rail.config import LiveRailConfig
from inout.live_rail.factory import build_port
from inout.live_rail.mt5_candle_port import MT5CandlePort, ReadOnlyTerminal
from inout.live_rail.ohlcv_replay_port import load_corpus_bars, read_corpus_rows
from inout.live_rail.resilience import CircuitBreaker, ReconnectPolicy
from inout.live_rail.types import ClockBasis, DataVenue
from live.order_manager import PaperVenueExecutor
from runtime.live_rail_orchestrator import LiveRailOrchestrator
from uat import safety_state

_SPEC = Path("configs/experimental/spec/live_rail_mt5_paper_run.json")
_HISTORY = 3
_CLOCK = load_clocks()["mt5_icmarkets_xau"]
_M15 = timedelta(minutes=15)


def _cfg(**mt5) -> LiveRailConfig:
    section = json.loads(_SPEC.read_text(encoding="utf-8"))["live_rail"]
    section["mt5_candles"].update({"history_bars": _HISTORY, "poll_seconds": 0.001, **mt5})
    return LiveRailConfig.from_prod_config(section)


def _now_period() -> datetime:
    now = datetime.now(timezone.utc)
    return datetime.fromtimestamp(now.timestamp() // 900 * 900, tz=timezone.utc)


def _rate(start_utc: datetime, close: float = 2000.0) -> dict:
    wall = from_utc_scalar(start_utc, _CLOCK).replace(tzinfo=timezone.utc)
    return {"time": int(wall.timestamp()), "open": close, "high": close + 1, "low": close - 1,
            "close": close + 0.001, "tick_volume": 100, "spread": 5, "real_volume": 0}


class FakeMT5:
    """Stands in for the MetaTrader5 module. Any order call fails the test."""

    TIMEFRAME_M15 = 15

    def __init__(self, polls: list, server: str = "ICMarketsSC-Demo") -> None:
        self.polls, self.server, self.connects, self.closed = list(polls), server, 0, False

    def initialize(self): self.connects += 1; return True
    def shutdown(self): self.closed = True
    def last_error(self): return (1, "fake")
    def account_info(self): return SimpleNamespace(server=self.server)
    def symbol_select(self, symbol, enable): return True
    def symbol_info(self, symbol): return SimpleNamespace(digits=2)
    def copy_rates_from_pos(self, symbol, timeframe, start, count):
        rates = self.polls.pop(0) if len(self.polls) > 1 else self.polls[0]
        return None if rates is None else rates[-count:]
    def order_send(self, *a, **k): raise AssertionError("the candle port must never send an order")
    def order_check(self, *a, **k): raise AssertionError("the candle port must never touch orders")


def _port(fake: FakeMT5, **mt5) -> MT5CandlePort:
    return MT5CandlePort(_cfg(**mt5), CircuitBreaker(2), ReconnectPolicy(0.0, 0.0, 5),
                         terminal=ReadOnlyTerminal(fake))


def _take(port: MT5CandlePort, n: int) -> list:
    async def go():
        out = []
        await port.start()
        try:
            async for bar in port.bars():
                out.append(bar)
                if len(out) == n:
                    break
        finally:
            await port.stop()
        return out
    return asyncio.run(asyncio.wait_for(go(), 10))


def _series(n: int, *, end: datetime | None = None) -> list[dict]:
    """n candles; the last one is the forming bar."""
    end = end or _now_period()
    return [_rate(end - _M15 * (n - 1 - i), 2000.0 + i) for i in range(n)]


def test_history_then_each_new_closed_candle_once() -> None:
    now = _now_period()
    first, second = _series(4, end=now - _M15), _series(5, end=now)
    fake = FakeMT5([first, first, second])
    bars = _take(_port(fake), 4)
    assert [b.period_start for b in bars] == [now - _M15 * k for k in (4, 3, 2, 1)]
    assert [b.candle.index for b in bars] == [0, 1, 2, 3]
    assert fake.closed


def test_forming_candle_is_never_emitted() -> None:
    now = _now_period()
    bars = _take(_port(FakeMT5([_series(4, end=now)])), 3)
    assert max(b.period_end for b in bars) == now


@pytest.mark.parametrize("start_utc, server_hour", [
    (datetime(2026, 7, 1, 13, 0, tzinfo=timezone.utc), 16),   # New York summer: server is UTC+3
    (datetime(2026, 1, 7, 13, 0, tzinfo=timezone.utc), 15),   # New York winter: server is UTC+2
])
def test_broker_time_becomes_utc(start_utc, server_hour) -> None:
    rates = _series(4, end=start_utc + _M15 * 3)
    assert datetime.fromtimestamp(rates[0]["time"], timezone.utc).hour == server_hour
    bar = _take(_port(FakeMT5([rates])), 1)[0]
    assert bar.period_start == bar.candle.timestamp == start_utc
    assert bar.clock_basis is ClockBasis.UTC_CORRECTED


def test_candle_carries_native_tick_volume_and_broker_precision() -> None:
    bar = _take(_port(FakeMT5([_series(4)])), 1)[0]
    assert (bar.venue, bar.n_ticks, bar.candle.volume) == (DataVenue.MT5_CANDLES, 0, 100.0)
    assert bar.candle.close == 2000.0  # 2000.001 at 2 digits


def test_terminal_handle_has_no_order_calls() -> None:
    terminal = ReadOnlyTerminal(FakeMT5([[]]))
    assert not [n for n in dir(terminal) if "order" in n or "position" in n]


def test_other_broker_server_is_refused() -> None:
    with pytest.raises(RuntimeError, match="reviewed for"):
        _take(_port(FakeMT5([_series(4)], server="OtherBroker-Live")), 1)


def test_candle_from_the_future_is_refused() -> None:
    with pytest.raises(RuntimeError, match="in the future"):
        _take(_port(FakeMT5([_series(4, end=_now_period() + timedelta(hours=3))])), 3)


def test_missing_candles_stop_the_run() -> None:
    now = _now_period()
    fake = FakeMT5([_series(4, end=now - _M15 * 20), _series(4, end=now)])
    with pytest.raises(RuntimeError, match="candles are missing"):
        _take(_port(fake), 4)


def test_failed_read_reconnects_then_recovers() -> None:
    fake = FakeMT5([None, _series(4)])
    assert len(_take(_port(fake), 3)) == 3
    assert fake.connects == 2


def test_repeated_failures_stop_the_run() -> None:
    with pytest.raises(RuntimeError, match="circuit open"):
        _take(_port(FakeMT5([None])), 1)


def test_missing_package_is_a_clear_refusal(monkeypatch) -> None:
    monkeypatch.setattr(port_mod, "_mt5", None)
    port = build_port(_cfg(), CircuitBreaker(2), ReconnectPolicy(0.0, 0.0, 5))
    assert isinstance(port, MT5CandlePort)
    with pytest.raises(RuntimeError, match="pip install MetaTrader5"):
        asyncio.run(port.start())


def test_mt5_section_is_required_for_the_mt5_venue() -> None:
    section = json.loads(_SPEC.read_text(encoding="utf-8"))["live_rail"]
    del section["mt5_candles"]
    with pytest.raises(KeyError, match="mt5_candles"):
        LiveRailConfig.from_prod_config(section)


# ── the runner ───────────────────────────────────────────────────────────────────

def _runner(monkeypatch, tmp_path, fake: FakeMT5) -> LiveRailOrchestrator:
    monkeypatch.setenv("LIVE_ENGINE_ENABLED", "1")
    return LiveRailOrchestrator.from_config(
        _cfg(), report_path=tmp_path / "audit.jsonl", port=_port(fake))


def test_run_refuses_until_the_kill_switch_is_set_up(monkeypatch, tmp_path) -> None:
    fake = FakeMT5([_series(4)])
    orch = _runner(monkeypatch, tmp_path, fake)
    with pytest.raises(RuntimeError, match="kill switch"):
        asyncio.run(orch.run_candles())
    assert fake.connects == 0


def test_run_separates_history_from_live_and_stays_on_paper(monkeypatch, tmp_path) -> None:
    safety_state.command("initialize", "test-mt5-candles", reviewed=True, expected_revision=0)
    orch = _runner(monkeypatch, tmp_path, FakeMT5([_series(4)]))
    assert isinstance(orch._ctx.orders._ex, PaperVenueExecutor)
    handled = []

    async def on_bar(bar):
        handled.append((orch._phase, bar.period_start))
        orch.closed_bars_seen += 1
        if len(handled) == _HISTORY:
            orch._strategy_halted = True

    monkeypatch.setattr(orch, "_on_closed_bar", on_bar)
    # The newest candle closed at this quarter hour: make "just closed" mean the whole of it.
    object.__setattr__(orch._ctx.cfg.mt5_candles, "max_live_lag_seconds", 900.0)
    assert asyncio.run(orch.run_candles()) == 1
    assert [p for p, _ in handled] == ["history", "history", "live"]
    records = [json.loads(line) for line in (tmp_path / "audit.jsonl").read_text().splitlines()]
    assert [(r["kind"], r["phase"], r["bars_before"]) for r in records] == [("LIVE_CANDLES", "live", 2)]


# ── replay: the same clock rule ──────────────────────────────────────────────────

def test_replay_converts_broker_time_like_the_backtest(tmp_path) -> None:
    csv = tmp_path / "XAUUSD_M15.csv"
    csv.write_text("timestamp,open,high,low,close,volume\n2026-07-01 16:00:00,1,2,0.5,1.5,10\n", encoding="utf-8")
    declare_in_process(csv, "mt5_icmarkets_xau", reason="test corpus on the MT5 server clock")
    bar = load_corpus_bars(csv, _cfg())[0]
    assert bar.period_start == datetime(2026, 7, 1, 13, 0, tzinfo=timezone.utc)
    assert bar.clock_basis is ClockBasis.UTC_CORRECTED


def test_replay_refuses_an_already_converted_timestamp(tmp_path) -> None:
    csv = tmp_path / "aware.csv"
    csv.write_text("timestamp,open,high,low,close,volume\n2026-07-01T16:00:00+00:00,1,2,0.5,1.5,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match="naive source-clock"):
        read_corpus_rows(csv)
