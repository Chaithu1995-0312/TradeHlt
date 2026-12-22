"""Forward PAPER run of ASIAN-CONT-XAUUSD-M30-V1 on live MT5 gold candles. No order path.

Reads closed M15 candles from the read-only MT5 port, applies the frozen rule in
``research.asian_continuation`` and writes what it would have done to ``events.jsonl``. It never
builds an order manager or an executor, so nothing can reach a broker.

A trade is forward evidence only when its entry was recorded live, within
``max_entry_lag_seconds`` of the signal candle closing. Entries found in the start-up history are
recorded as ``history`` and left out of the summary.

Restarting with the same output directory continues the same record: the strategy is rebuilt from the
candle history, so a trade opened before the restart is still closed, and nothing is written twice.

    PYTHONPATH=src python -m research.asian_continuation_paper --paper --out results/paper/asian_continuation
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Optional

from core.position_sizing import size_trade_lots
from execution.primitives.costs import EXIT_ORDER_STOP, ComponentCostModel
from inout.live_rail.config import LiveRailConfig
from inout.live_rail.mt5_candle_port import MT5CandlePort
from inout.live_rail.resilience import CircuitBreaker, ReconnectPolicy
from research.asian_continuation import STRATEGY_ID, AsianContinuation, PaperPosition, load_frozen_spec

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs/research/asian_continuation_paper.json"


def load_config(path: Path = CONFIG) -> dict:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if cfg["strategy_id"] != STRATEGY_ID:
        raise ValueError(f"{path}: config is for {cfg['strategy_id']!r}, not {STRATEGY_ID}")
    return cfg


def build_port(cfg: dict, terminal=None) -> MT5CandlePort:
    section = json.loads((ROOT / cfg["candle_feed_config"]).read_text(encoding="utf-8"))["live_rail"]
    rail = LiveRailConfig.from_prod_config(section)
    rail.assert_safe_to_start()
    rail = replace(rail, mt5_candles=replace(rail.mt5_candles, history_bars=int(cfg["history_bars"])))
    r = rail.reconnect
    return MT5CandlePort(rail, CircuitBreaker(r.fail_count_disable),
                         ReconnectPolicy(r.base_delay_s, r.max_delay_s, r.max_attempts), terminal=terminal)


class PaperRun:
    """Applies the rule to closed bars and keeps the append-only record."""

    def __init__(self, cfg: dict, out: Path, *, quote: Callable[[], Optional[tuple]],
                 now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)):
        self._cfg, self._quote, self._now = cfg, quote, now
        spec = load_frozen_spec(ROOT)
        self._strategy = AsianContinuation(spec)
        self._candle = timedelta(minutes=spec["signal_timeframe_minutes"])
        cost = ComponentCostModel.from_spec_block(spec["round_trip_cost"], instrument=spec["instrument"])
        self._stop_cost = cost.entry_leg_price() + cost.exit_leg_price(EXIT_ORDER_STOP)
        out.mkdir(parents=True, exist_ok=True)
        self._events, self._summary = out / "events.jsonl", out / "summary.json"
        self._opened: dict = {}
        self._closed: dict = {}
        if self._events.exists():
            for line in self._events.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                if row["kind"] == "OPEN":
                    self._opened[row["signal_at"]] = row
                elif row["kind"] in ("CLOSE", "UNRESOLVED"):
                    self._closed[row["signal_at"]] = row
        self._live = False
        self._write("STARTED", risk_usd=cfg["risk_usd"], max_entry_lag_seconds=cfg["max_entry_lag_seconds"])

    def on_bar(self, bar) -> None:
        candle = replace(bar.candle, timestamp=bar.period_start.replace(tzinfo=None))   # canonical UTC
        for event in self._strategy.on_candle(candle):
            key = event.signal_at.isoformat()
            if isinstance(event, PaperPosition):
                if key not in self._opened:
                    self._open(event, key)
            elif key in self._opened and key not in self._closed:
                self._close(event, key)
        if not self._live and self._lag(bar.period_end) <= self._cfg["max_entry_lag_seconds"]:
            self._live = True
            self._write("LIVE", candle=candle.timestamp.isoformat())
            self._flag_unresolved()

    def _lag(self, moment: datetime) -> float:
        return (self._now() - moment).total_seconds()

    def _open(self, p: PaperPosition, key: str) -> None:
        lag = self._lag(p.signal_at.replace(tzinfo=timezone.utc) + self._candle)
        live = lag <= self._cfg["max_entry_lag_seconds"]
        c = self._cfg
        # risk_usd is already in dollars, so the sizing function's INR rate is 1.
        lots, reason = size_trade_lots(c["risk_usd"], 1.0, p.risk + self._stop_cost,
                                       c["contract_size"], c["lot_step"], c["lot_min"], c["lot_max"])
        self._opened[key] = self._write(
            "OPEN", signal_at=key, phase="live" if live else "history", lag_seconds=round(lag, 1),
            side="BUY" if p.direction == "long" else "SELL", entry=p.entry, stop=p.stop, target=p.target,
            lots=lots, no_size_reason=reason, **self._bid_ask(live))
        if live:
            self._save_summary()

    def _close(self, t, key: str) -> None:
        opened = self._opened[key]
        live = self._lag(t.exit_at.replace(tzinfo=timezone.utc) + self._candle) <= self._cfg["max_entry_lag_seconds"]
        ounces = (opened["lots"] or 0.0) * self._cfg["contract_size"]
        self._closed[key] = self._write(
            "CLOSE", signal_at=key, phase=opened["phase"], exit_at=t.exit_at.isoformat(), exit_by=t.exit_kind,
            exit_price=t.exit_price, gross_r=round(t.gross_r, 4), net_r=round(t.net_r, 4), nights=t.nights,
            net_usd=round(t.net_r * abs(t.entry - t.stop) * ounces, 2), **self._bid_ask(live))
        if opened["phase"] == "live":
            self._save_summary()

    def _flag_unresolved(self) -> None:
        """A recorded trade the candle history cannot finish is reported, never guessed."""
        current = self._strategy.position
        for key in [k for k in self._opened if k not in self._closed]:
            if current is None or current.signal_at.isoformat() != key:
                self._closed[key] = self._write(
                    "UNRESOLVED", signal_at=key, phase=self._opened[key]["phase"],
                    note="the candle history no longer covers this trade; its result is unknown")
        self._save_summary()

    def _bid_ask(self, live: bool) -> dict:
        """The broker's real prices at that moment, to compare with the modelled costs."""
        quote = self._quote() if live else None
        return {"bid": quote[0], "ask": quote[1]} if quote else {"bid": None, "ask": None}

    def _write(self, kind: str, **fields) -> dict:
        row = {"timestamp": self._now().isoformat(), "kind": kind, "strategy_id": STRATEGY_ID, **fields}
        with open(self._events, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)
        return row

    def _save_summary(self) -> None:
        live = {k: r for k, r in self._opened.items() if r["phase"] == "live"}
        done = [self._closed[k] for k in live if self._closed.get(k, {}).get("kind") == "CLOSE"]
        spreads = [r["ask"] - r["bid"] for r in live.values() if r["bid"] is not None]
        self._summary.write_text(json.dumps({
            "strategy_id": STRATEGY_ID, "status": "PAPER_ONLY_NOT_PROVEN", "risk_usd": self._cfg["risk_usd"],
            "forward_entries": len(live), "forward_closed": len(done),
            "forward_unresolved": sum(self._closed.get(k, {}).get("kind") == "UNRESOLVED" for k in live),
            "mean_net_r": round(sum(r["net_r"] for r in done) / len(done), 4) if done else None,
            "net_usd": round(sum(r["net_usd"] for r in done), 2),
            "mean_entry_spread_usd": round(sum(spreads) / len(spreads), 3) if spreads else None,
        }, indent=2) + "\n", encoding="utf-8")


async def run(port: MT5CandlePort, paper: PaperRun) -> None:
    await port.start()
    try:
        async for bar in port.bars():
            paper.on_bar(bar)
    finally:
        await port.stop()


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description=f"Live-candle paper run of {STRATEGY_ID}. Ctrl+C stops it.")
    parser.add_argument("--paper", action="store_true", help="required: this strategy is off by default")
    parser.add_argument("--out", type=Path, required=True, help="record directory; reuse it after a restart")
    args = parser.parse_args(argv)
    if not args.paper:
        parser.error(f"{STRATEGY_ID} is off by default and paper only; pass --paper to run it")
    cfg = load_config()
    port = build_port(cfg)
    try:
        asyncio.run(run(port, PaperRun(cfg, args.out, quote=port.quote)))
    except KeyboardInterrupt:
        return 0
    except RuntimeError as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
