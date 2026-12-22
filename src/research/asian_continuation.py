"""ASIAN-CONT-XAUUSD-M30-V1: frozen Asian-hours continuation rule for gold. PAPER ONLY, NOT PROVEN.

Three 30-minute candles in a row close the same way and the last one closes beyond yesterday's
high (buy) or low (sell), between 00:00 and 07:00 UTC. Rule and numbers:
docs/research/asian-continuation-xauusd-v1/specification.json (hash-pinned by freeze.json).

Off by default: nothing in the runtime, the active config or the live rail imports this module, it
holds no order port, and the replay command refuses to run without ``--paper``. It does not call
CRT formation, fusion or Ultron.

    PYTHONPATH=src python -m research.asian_continuation --paper <XAUUSD_M15.csv> <new output dir>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from config_layer.crt_engine_v2 import Candle, RangeDetector
from execution.primitives.costs import (
    EXIT_ORDER_LIMIT, EXIT_ORDER_MARKET, EXIT_ORDER_STOP, ComponentCostModel,
)
from execution.primitives.forward_walk import AdverseFill, walk_prices
from features.market_calendar import CalendarSpec, get_calendar, rollover_weekdays
from features.parent_candle import ParentCandleBuilder

STRATEGY_ID = "ASIAN-CONT-XAUUSD-M30-V1"
PACKAGE = "docs/research/asian-continuation-xauusd-v1"
FREEZE_HASH = "7020d1feaf184e27799e91739840f8950767e0857513c6edc234a56aa187d5c3"

_EXIT_ORDERS = {"SL_HIT": EXIT_ORDER_STOP, "TP_HIT": EXIT_ORDER_LIMIT, "TIMEOUT": EXIT_ORDER_MARKET}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_frozen_spec(root: Path) -> dict:
    """The specification, after checking every pinned file. Drift or live authority raises."""
    folder = Path(root) / PACKAGE
    if _sha256(folder / "freeze.json") != FREEZE_HASH:
        raise ValueError("freeze hash drift")
    frozen = json.loads((folder / "freeze.json").read_text(encoding="utf-8"))["frozen_files"]
    for name, expected in frozen.items():
        if _sha256(Path(root) / name) != expected:
            raise ValueError("frozen file hash drift: " + name)
    spec = json.loads((folder / "specification.json").read_text(encoding="utf-8"))
    require_paper_only(spec)
    return spec


def require_paper_only(spec: dict) -> None:
    authority = spec["authority"]
    if (spec["strategy_id"] != STRATEGY_ID or authority["mode"] != "PAPER_ONLY"
            or authority["enabled_by_default"] or authority["order_placement_allowed"]):
        raise ValueError(f"{STRATEGY_ID} is a paper-only strategy and has no order path")


@dataclass(frozen=True)
class PaperPosition:
    direction: str               # "long" | "short"
    signal_at: datetime          # UTC open of the signal candle
    signal_index: int
    entry: float
    stop: float
    target: float
    risk: float                  # stop distance, price units


@dataclass(frozen=True)
class PaperTrade:
    direction: str
    signal_at: datetime
    entry: float
    stop: float
    target: float
    exit_at: datetime            # UTC open of the candle that closed the trade
    exit_price: float
    exit_kind: str               # SL_HIT | TP_HIT | TIMEOUT
    nights: float                # swap nights charged (Wednesday counts 3)
    gross_r: float
    net_r: float


class AsianContinuation:
    """Feed M15 candles (canonical UTC, in order); returns what happened when a 30-minute candle closes.

    Only finished candles are used. A 30-minute candle finishes when its last M15 child arrives,
    or, if that child is missing from the feed, when the next M15 candle arrives.
    """

    def __init__(self, spec: dict, calendar: Optional[CalendarSpec] = None):
        require_paper_only(spec)
        self._entry, self._exit = spec["entry"], spec["exit"]
        self._minutes = int(spec["signal_timeframe_minutes"])
        self._base = int(spec["base_timeframe_minutes"])
        self._calendar = calendar or get_calendar(spec["calendar"])
        self._cost = ComponentCostModel.from_spec_block(spec["round_trip_cost"], instrument=spec["instrument"])
        self._days = ParentCandleBuilder("D1", calendar=self._calendar)
        self._history: deque = deque(maxlen=max(self._exit["atr_period"] + 1,
                                               self._entry["same_direction_candles"]))
        self._children: list = []
        self._slot: Optional[datetime] = None
        self._closed = 0
        self._last: Optional[datetime] = None
        self._bars_held = 0
        self.position: Optional[PaperPosition] = None
        self.trades: list[PaperTrade] = []

    def on_candle(self, candle: Candle) -> list:
        """Returns the PaperPosition opened and/or PaperTrade closed by this candle (often empty)."""
        if self._last is not None and candle.timestamp <= self._last:
            raise ValueError(f"candles must arrive in order: {candle.timestamp} after {self._last}")
        self._last = candle.timestamp
        wall = self._calendar.wall(candle.timestamp)
        offset = wall.minute % self._minutes
        slot = wall.replace(minute=wall.minute - offset, second=0, microsecond=0)
        events = []
        if self._children and slot != self._slot:
            events += self._finish()
        self._slot = slot
        self._children.append(candle)
        if offset + self._base >= self._minutes:
            events += self._finish()
        return events

    def _finish(self) -> list:
        kids, self._children = self._children, []
        bar = Candle(timestamp=self._calendar.to_utc(self._slot), open=kids[0].open,
                     high=max(k.high for k in kids), low=min(k.low for k in kids),
                     close=kids[-1].close, volume=sum(k.volume for k in kids), index=self._closed)
        self._closed += 1
        self._days.push(bar)
        self._history.append(bar)
        if self.position is not None:       # one trade at a time: no new signal on the exit candle
            return self._manage(bar)
        return self._signal(bar)

    def _signal(self, bar: Candle) -> list:
        rule = self._entry
        day = self._days.parent_candle      # last FINISHED market day
        if (day is None or bar.index < rule["warmup_candles"]
                or not rule["utc_open_hour_from"] <= bar.timestamp.hour < rule["utc_open_hour_before"]):
            return []
        ups = [c.close >= c.open for c in list(self._history)[-rule["same_direction_candles"]:]]
        if all(ups) and bar.close > day.high:
            direction, sign = "long", 1.0
        elif not any(ups) and bar.close < day.low:
            direction, sign = "short", -1.0
        else:
            return []
        atr = RangeDetector.compute_atr(None, list(self._history), self._exit["atr_period"])
        if atr <= 0:
            return []
        risk = self._exit["stop_atr"] * atr
        self.position = PaperPosition(direction, bar.timestamp, bar.index, bar.close,
                                      bar.close - sign * risk,
                                      bar.close + sign * self._exit["target_atr"] * atr, risk)
        self._bars_held = 0
        return [self.position]

    def _manage(self, bar: Candle) -> list:
        p = self.position
        self._bars_held += 1
        # The canonical walker decides this one candle. Slippage is charged as cost, not in the fill.
        walk = walk_prices(p.direction, p.entry, p.stop, p.target, [bar], entry_index=p.signal_index,
                           risk_distance=p.risk, adverse_fill=AdverseFill(stop_slippage=0.0))
        kind = walk.outcome.outcome
        if kind == "TIMEOUT" and self._bars_held < self._exit["max_candles"]:
            return []
        self.position = None
        self.trades.append(self._book(p, bar, kind, walk.exit_price))
        return [self.trades[-1]]

    def _book(self, p: PaperPosition, bar: Candle, kind: str, price: float) -> PaperTrade:
        nights = sum(self._cost.swap_night_weight(d)
                     for d in rollover_weekdays(self._calendar, p.signal_at, bar.timestamp))
        swap = self._cost.swap_long_per_night if p.direction == "long" else self._cost.swap_short_per_night
        gross = (price - p.entry) if p.direction == "long" else (p.entry - price)
        cost = self._cost.entry_leg_price() + self._cost.exit_leg_price(_EXIT_ORDERS[kind])
        return PaperTrade(p.direction, p.signal_at, p.entry, p.stop, p.target, bar.timestamp, price, kind,
                          nights, gross / p.risk, (gross - cost + swap * nights) / p.risk)


def compare(strategy: AsianContinuation, root: Path) -> list:
    """Differences from the frozen reference trades (empty = same). Prices to the cent, R to 3 decimals.

    The reference closed its last trade at the final price of the file. A paper run leaves that trade
    open, so an open position is compared on its entry, stop and target only.
    """
    stamp = "%Y-%m-%d %H:%M"
    side = {"long": "BUY", "short": "SELL"}
    # Recorded trades, not candles: candles only enter through CandleLoader in main().
    rows = csv.DictReader((Path(root) / "docs/research/asian-continuation-xauusd-v1/reference_trades.csv")
                          .read_text(encoding="utf-8").splitlines())
    want = [((r["signal_candle_utc"], r["side"]),
             (float(r["entry"]), float(r["stop"]), float(r["target"])),
             (r["exit_candle_utc"], float(r["R_after_costs"]))) for r in rows]
    got = [((t.signal_at.strftime(stamp), side[t.direction]), (t.entry, t.stop, t.target),
            (t.exit_at.strftime(stamp), t.net_r)) for t in strategy.trades]
    p = strategy.position
    if p is not None:
        got.append(((p.signal_at.strftime(stamp), side[p.direction]), (p.entry, p.stop, p.target), None))
    out = [] if len(got) == len(want) else [f"trade count {len(got)}, reference {len(want)}"]
    for g, w in zip(got, want):
        same = g[0] == w[0] and all(abs(x - y) <= 0.00501 for x, y in zip(g[1], w[1]))
        if g[2] is not None:
            same = same and g[2][0] == w[2][0] and abs(g[2][1] - w[2][1]) <= 0.000501
        if not same:
            out.append(f"{g} != {w}")
    return out


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Paper replay of " + STRATEGY_ID)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("output", type=Path, help="new or empty directory")
    parser.add_argument("--paper", action="store_true", help="required: this strategy is off by default")
    args = parser.parse_args(argv)
    if not args.paper:
        parser.error(f"{STRATEGY_ID} is off by default and paper only; pass --paper to replay it")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("output directory is not empty")

    from runtime.backtest_v2 import CandleLoader

    root = Path(__file__).resolve().parents[2]
    strategy = AsianContinuation(load_frozen_spec(root))
    loader = CandleLoader(str(args.corpus), "XAUUSD")
    for candle in loader.stream():
        strategy.on_candle(candle)
    differences = compare(strategy, root)
    n = len(strategy.trades)
    summary = {"strategy_id": STRATEGY_ID, "status": "PAPER_ONLY_NOT_PROVEN", "corpus": loader.filepath,
               "corpus_sha256": _sha256(Path(loader.filepath)), "trades": n,
               "mean_net_r": sum(t.net_r for t in strategy.trades) / n if n else None,
               "open_position": asdict(strategy.position) if strategy.position else None,
               "reference_differences": differences}
    args.output.mkdir(parents=True, exist_ok=True)
    with open(args.output / "trades.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(PaperTrade.__dataclass_fields__))
        writer.writeheader()
        writer.writerows(asdict(t) for t in strategy.trades)
    text = json.dumps(summary, indent=2, default=str)
    (args.output / "summary.json").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
