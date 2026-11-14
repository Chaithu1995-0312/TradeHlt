"""Canonical backtest decisions at the venue boundary; no financial re-derivation.

The open-stream adapter is intentionally paper-only at its caller. It does not
turn modelled fills into broker evidence or grant sealed historical-run identity.
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os


@dataclass(frozen=True)
class StrategyOrderStep:
    timestamp: datetime
    state: str
    order: dict | None
    closed: tuple
    rejected: tuple
    balance: float

    @classmethod
    def capture(cls, candle, journal, engine, closed_before, rejected_before):
        record, trade = journal.open_trade, engine.state.active_trade
        order = None
        if record is not None and record.opened_at == candle.timestamp:
            if trade is None or trade.id != record.trade_id:
                raise RuntimeError("strategy/journal order identity mismatch")
            direction = 1 if record.direction == "LONG" else -1
            order = {
                "execution_id": record.trade_id,
                "symbol": record.instrument,
                "direction": direction,
                "entry_type": "MARKET",
                "entry_price": record.entry_price_raw,
                "stop_loss": trade.sl_price,
                "take_profit_1": record.tp1_price,
                "take_profit_2": record.tp2_price,
                "position_size": record.position_size,
                "risk_fraction": record.risk_pct,
                "risk_percent": record.risk_pct * 100.0,
                "strategy_source": "backtest_v2",
                "ledger_entry_price": record.entry_price_fill,
                "ledger_stop_loss": record.sl_price,
            }
        return cls(candle.timestamp, engine.state.current_state.name, order,
                   tuple(deepcopy(journal.closed[closed_before:])),
                   tuple(deepcopy(journal.rejections[rejected_before:])),
                   journal.cap.current_capital)


class BacktestOrderSession:
    """Resume BacktestRunner at bar boundaries instead of independently planning.

    A missing/failed/ambiguous venue acknowledgement halts this session. It must
    never continue a simulated position that is not known to exist at the venue.
    Disconnect/close does not liquidate. Restart recovery requires reconciliation.
    """

    def __init__(self, runner, feature_provider, *, config_snapshot=None):
        if runner.cfg.entry_semantics != "approval_bar_close" or runner.cfg.tp1_partial:
            raise ValueError("aligned live requires approval_bar_close and TP2-only exits")
        if runner.cfg.decider != "engine":
            raise ValueError("aligned live requires the engine decision authority")
        self.runner = runner
        self._provider = feature_provider
        self._snapshot = config_snapshot
        self._config = self._fingerprint() if config_snapshot is not None else None
        self._pending = deque()
        self._last_timestamp = None
        self._halted = False
        self._ack_pending = None
        self._walk = runner.iter_steps(self._source(), 0, open_stream=True,
                                       feature_provider=feature_provider)

    def _fingerprint(self):
        from dataclasses import asdict
        snapshot = {"production": self._snapshot(), "resolved": asdict(self.runner.cfg),
                    "overrides": {key: os.environ.get(key) for key in
                                  ("TRUST_INTRABAR_TOUCH", "BACKTEST_ENGINE_GATE",
                                   "BACKTEST_BYPASS_ZONE_INVALID")}}
        return hashlib.sha256(json.dumps(snapshot, sort_keys=True,
                                         default=str).encode("utf-8")).hexdigest()

    @classmethod
    def from_prod_config(cls, symbol, timeframe, feature_provider, *, scorer_mode=None):
        from config_layer.production_config import get_full_config_dict, get_prod_config, get_active_version
        from features.market_calendar import calendar_for_instrument
        from runtime.backtest_v2 import BacktestConfig, BacktestRunner, MultiInstrumentRunner, DEFAULT_SCORER_MODE
        if scorer_mode is None:
            scorer_mode = DEFAULT_SCORER_MODE
        if scorer_mode not in ("static", "calibrated"):
            raise ValueError("live scorer mode must be an explicit backtest scorer selection")
        cfg = BacktestConfig.from_prod_config(
            instrument=symbol, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP[symbol],
            crt_config=get_prod_config(symbol),
            scorer_mode=scorer_mode,
            allow_router_crt_config=False, strategy_id="")
        if cfg.timeframe != timeframe:
            raise ValueError("live/backtest timeframe mismatch")
        runner = BacktestRunner(cfg)
        runner.calendar = calendar_for_instrument(symbol)
        return cls(runner, feature_provider, config_snapshot=lambda: {
            "active_version": get_active_version(), "config": get_full_config_dict()})

    def _source(self):
        while True:
            if not self._pending:
                raise RuntimeError("strategy source advanced without a closed candle")
            yield self._pending.popleft()

    def push(self, candle):
        if self._halted or self._ack_pending is not None:
            raise RuntimeError("strategy session requires venue reconciliation")
        if self._snapshot is not None and self._fingerprint() != self._config:
            self._halted = True
            raise RuntimeError("strategy configuration changed during live session")
        if candle.timestamp.tzinfo is None or candle.timestamp.utcoffset() is None:
            raise ValueError("live strategy requires an explicit UTC candle timestamp")
        candle = deepcopy(candle)
        candle.timestamp = candle.timestamp.astimezone(timezone.utc)
        if self._last_timestamp is not None and candle.timestamp <= self._last_timestamp:
            raise ValueError("duplicate or reordered live strategy candle")
        self._pending.append(candle)
        try:
            step = next(self._walk)
        except Exception:
            self._halted = True
            raise
        self._last_timestamp = candle.timestamp
        if step.order is not None or step.closed:
            self._ack_pending = step
        return step

    def acknowledge(self, *, accepted: bool):
        if self._ack_pending is None:
            raise RuntimeError("no strategy venue acknowledgement pending")
        self._ack_pending = None
        if accepted is not True:
            self._halted = True

    def close(self):
        self._walk.close()
        self.runner._sweep_tracer.close()
        self._halted = True


def install_feature_frame(runner, candle, snapshot):
    """Install this closed prefix's actual pipeline arrays; never zero-fill a row."""
    import numpy as np
    from features.feature_schema import CANONICAL_FEATURES
    vectors, timestamps, extras, context = snapshot
    if vectors is None:
        vectors = np.empty((0, len(CANONICAL_FEATURES)))
    if vectors.ndim != 2 or vectors.shape[1] != len(CANONICAL_FEATURES):
        raise ValueError("live feature frame schema mismatch")
    key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
    if any(ts > key for ts in timestamps):
        raise ValueError("live feature frame contains future rows")
    if len(timestamps) != len(vectors):
        raise ValueError("live feature frame timestamp/vector mismatch")
    if set(timestamps.values()) != set(range(len(vectors))):
        raise ValueError("live feature frame has invalid row indices")
    if not np.isfinite(vectors).all():
        raise ValueError("live feature frame contains invalid measurements")
    if key in timestamps:
        current = vectors[timestamps[key]]
        for name in ("open", "high", "low", "close", "volume"):
            expected = np.asarray(getattr(candle, name), dtype=vectors.dtype).item()
            if current[list(CANONICAL_FEATURES).index(name)] != expected:
                raise ValueError("live feature/candle OHLCV mismatch: " + name)
    runner.feature_vectors = vectors
    runner.feature_ts_to_idx = dict(timestamps)
    runner._resolver_extra_arrays = extras
    runner._strategy_swing_arrays = context
    runner._features_expected = True
    runner._bar_feature_frame = None
