"""Live-candle paper run of ASIAN-CONT-XAUUSD-M30-V1: same trades as the replay, restart-safe, no orders."""
import asyncio
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import research.asian_continuation_paper as paper
from data_ingestion.clock_contract import from_utc_scalar
from data_ingestion.clock_registry import load_clocks
from inout.live_rail.mt5_candle_port import ReadOnlyTerminal
from tests.research.test_asian_continuation import M15, _after, run, setup, walk

CLOCK = load_clocks()["mt5_icmarkets_xau"]
CFG = {**paper.load_config(), "history_bars": 300}


class FakeMT5:
    """Stands in for the MetaTrader5 module: each poll shows one more candle. Any order call fails."""

    TIMEFRAME_M15 = 15

    def __init__(self, bars, shown, bid_ask=(100.0, 100.2)):
        self.rates = [self._rate(b) for b in bars]
        self.shown, self.bid_ask = shown, bid_ask

    @staticmethod
    def _rate(b):
        wall = from_utc_scalar(b.timestamp, CLOCK).replace(tzinfo=timezone.utc)
        return {"time": int(wall.timestamp()), "open": b.open, "high": b.high, "low": b.low, "close": b.close,
                "tick_volume": 10, "spread": 5, "real_volume": 0}

    def initialize(self): return True
    def shutdown(self): pass
    def last_error(self): return (1, "fake")
    def account_info(self): return SimpleNamespace(server=CLOCK.server)
    def symbol_select(self, symbol, enable): return True
    def symbol_info(self, symbol): return SimpleNamespace(digits=8, bid=self.bid_ask[0], ask=self.bid_ask[1])

    def copy_rates_from_pos(self, symbol, timeframe, start, count):
        if self.shown > len(self.rates):
            raise KeyboardInterrupt
        out = self.rates[max(0, self.shown - count):self.shown]
        self.shown += 1
        return out

    def order_send(self, *a, **k): raise AssertionError("a paper run must never send an order")


def play(bars, out, *, shown=None, cfg=CFG, bid_ask=(100.0, 100.2)):
    """Run over ``bars``; the last one is still forming. The clock is 2 s after the newest closed candle.
    ``shown`` = candles visible at the first poll."""
    fake = FakeMT5(bars, shown or cfg["history_bars"] + 1, bid_ask)
    port = paper.build_port(cfg, terminal=ReadOnlyTerminal(fake))
    port._mt5_cfg = paper.replace(port._mt5_cfg, poll_seconds=0.0)
    clock = lambda: bars[fake.shown - 3].timestamp.replace(tzinfo=timezone.utc) + M15 + timedelta(seconds=2)
    try:
        asyncio.run(paper.run(port, paper.PaperRun(cfg, out, quote=port.quote, now=clock)))
    except KeyboardInterrupt:
        pass
    return [json.loads(x) for x in (out / "events.jsonl").read_text().splitlines()]


def rows(events, kind):
    return [e for e in events if e["kind"] == kind]


BARS = walk(days=40)


def test_live_run_takes_the_same_trades_as_the_replay(tmp_path):
    events = play(BARS, tmp_path)
    want = run(BARS[:-1])[0].trades
    got = rows(events, "CLOSE")
    assert len(want) >= 5 and len(got) == len(want)
    for g, w in zip(got, want):
        assert g["signal_at"] == w.signal_at.isoformat() and g["exit_at"] == w.exit_at.isoformat()
        assert g["net_r"] == pytest.approx(w.net_r, abs=1e-4)
    live = [o for o in rows(events, "OPEN") if o["phase"] == "live"]
    assert live and all(o["lag_seconds"] == 2 and o["ask"] - o["bid"] == pytest.approx(0.2) for o in live)
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["counted_trades"] == 0 and summary["status"] == "RUNNING"      # before the registered start
    assert len(summary["registration_sha256"]) == 64


def test_restart_continues_the_record_and_writes_nothing_twice(tmp_path):
    whole = play(BARS, tmp_path / "whole")
    opened = [e["signal_at"] for e in rows(whole, "OPEN") if e["phase"] == "live"]
    middle = datetime.fromisoformat(opened[2])                      # stop while this trade is open
    cut = next(i for i, b in enumerate(BARS) if b.timestamp > middle + timedelta(hours=1))
    play(BARS[:cut], tmp_path / "parts")
    # The PC was off for 40 candles, then starts again with enough history.
    parts = play(BARS, tmp_path / "parts", shown=cut + 40, cfg={**CFG, "history_bars": cut + 39})
    assert len(rows(parts, "STARTED")) == 2
    strip = lambda es, k: [(e["signal_at"], e.get("net_r"), e.get("exit_at")) for e in rows(es, k)]
    assert strip(parts, "OPEN") == strip(whole, "OPEN") and strip(parts, "CLOSE") == strip(whole, "CLOSE")
    assert next(e for e in rows(parts, "CLOSE") if e["signal_at"] == opened[2])["phase"] == "live"
    assert not rows(parts, "UNRESOLVED")


def test_history_entries_are_not_forward_evidence(tmp_path):
    bars, at = setup()
    bars = _after(bars, at, *[(101.5, 101.6, 101.4, 101.5)] * 12)
    events = play(bars, tmp_path, cfg={**CFG, "history_bars": len(bars) - 1})
    assert [o["phase"] for o in rows(events, "OPEN")] == ["history"]
    assert json.loads((tmp_path / "summary.json").read_text())["counted_trades"] == 0


def test_planned_risk_is_never_exceeded_and_too_wide_a_stop_gets_no_size(tmp_path):
    bars, at = setup()
    bars = _after(bars, at, (101.5, 101.6, -100, 100), (100, 100, 100, 100), (100, 100, 100, 100))
    events = play(bars, tmp_path / "a", shown=len(bars) - 3, cfg={**CFG, "history_bars": len(bars) - 4})
    trade, order = rows(events, "CLOSE")[0], rows(events, "OPEN")[0]
    assert order["lots"] > 0 and order["phase"] == "live" and -60 <= trade["net_usd"] < -40
    small = play(bars, tmp_path / "b", shown=len(bars) - 3, cfg={**CFG, "history_bars": len(bars) - 4, "risk_usd": 2.0})
    assert rows(small, "OPEN")[0]["lots"] is None and rows(small, "CLOSE")[0]["net_usd"] == 0


def test_a_trade_the_history_cannot_finish_is_reported_unknown(tmp_path):
    (tmp_path / "events.jsonl").write_text(json.dumps(
        {"kind": "OPEN", "signal_at": "2023-06-01T02:00:00", "phase": "live", "lots": 0.01, "side": "BUY",
         "entry": 100.0, "stop": 98.0, "bid": None, "ask": None}) + "\n")
    events = play(BARS[:330], tmp_path)
    assert [e["signal_at"] for e in rows(events, "UNRESOLVED")] == ["2023-06-01T02:00:00"]


def test_off_by_default_and_no_order_code(tmp_path, capsys):
    with pytest.raises(SystemExit):
        paper.main(["--out", str(tmp_path)])
    assert "off by default" in capsys.readouterr().err
    source = open(paper.__file__, encoding="utf-8").read()
    assert not any(word in source for word in ("order_send", "OrderManager(", "VenueExecutor", "live_engine_hook"))
    assert paper.load_config()["risk_usd"] == 60.0
