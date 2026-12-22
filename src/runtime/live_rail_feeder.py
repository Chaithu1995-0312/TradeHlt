"""Live-rail feature feeder (PR-4b).

FeaturePipeline fills trade_data. FeatureStore (inside the hook) validates.
Do not invent a third 48-dim builder. Do not zero-fill.
"""
from __future__ import annotations

from typing import Any, Mapping

import pandas as pd

from features.feature_pipeline import FeaturePipeline, build_features, required_warmup_rows
from features.feature_schema import CANONICAL_FEATURES
from features.strategy_context import (
    STRATEGY_CONTEXT_KEY, build_context, context_arrays, context_for_row,
)
from inout.live_rail.types import ClosedBar, DataVenue
from utils.logging_config import get_flow_logger

logger = get_flow_logger("LIVE_RAIL")

# Hook _build_ohlcv_and_auxiliary still _req's the v3 name (live_engine_hook).
_HOOK_MACD_ALIAS = "macd_hist"

_IDENTITY_KEYS = ("symbol", "timeframe", "timestamp")
_OHLCV_KEYS = ("open", "high", "low", "close", "volume")
_PORTFOLIO_KEYS = (
    "account_balance",
    "total_open_risk_pct",
    "trades_today",
    "daily_loss_pct",
    "open_positions",
)
_FRAG2_KEY = "positions"
#: trade_data key carrying the shadow CRT engine's stop per direction (crt_engine_stop only).
CRT_SHADOW_KEY = "crt_shadow_stop"

# Hook `_req` names that are NOT hook-derived from OHLCV (those the feeder must supply).
_HOOK_REQ_FROM_PIPELINE = (
    "atr_relative",
    "ema_fast",
    "ema_slow",
    "ema_spread",
    "trend_bias",
    "ma_slope_z",
    "momentum_score",
    "volatility_ratio",
    "volume_ratio",
    "sweep_detected",
    "liquidity_sweep",
    "break_of_structure",
    "swing_high",
    "swing_low",
    "higher_high",
    "lower_low",
    "volatility_regime",
    "rsi_14",
    "macd_line",
    "macd_signal",
    _HOOK_MACD_ALIAS,
    "hour_of_day",
    "disp_strength",
    "retest_depth",
    "candles_since_sweep",
)

# Schema v5 remainder the existing hook auxiliary does NOT emit (landmine, not a new F-id).
_V5_HOOK_GAP = (
    "liquidity_distance",
    "liquidity_proximity_score",
    "volume_spike",
    "order_block_distance",
    "fvg_distance",
    "breaker_distance",
    "mitigation_block_distance",
    "pdh_distance",
    "pdl_distance",
    "eqh_distance",
    "eql_distance",
    "change_of_character",
)

REQUIRED_LIVE_TRADE_DATA_KEYS: frozenset[str] = frozenset(
    _IDENTITY_KEYS
    + _OHLCV_KEYS
    + _PORTFOLIO_KEYS
    + (_FRAG2_KEY,)
    + _HOOK_REQ_FROM_PIPELINE
    + _V5_HOOK_GAP
    + tuple(CANONICAL_FEATURES)
)


class LiveRailFeeder:
    """Rolling 6-col window → FeaturePipeline last row → live trade_data.

    ``ready()`` is True only when finalize() has produced a valid last row.
    That is ``len(bars) > required_warmup_rows()`` (T-16: drop count 78 ⇒ first
    usable bar is index 78, the 79th push). Length == 78 is not enough.
    """

    def __init__(self, *, symbol: str, timeframe: str, crt_shadow=None) -> None:
        """`crt_shadow`: a `runtime.crt_bar_driver.CRTShadowEngine`, only when
        `execution_planner.live_sl_anchor == "crt_engine_stop"`. None (the default) leaves
        the feeder exactly as before and emits no `crt_shadow` key."""
        if not symbol.strip():
            raise ValueError("LiveRailFeeder: empty symbol")
        if not timeframe.strip():
            raise ValueError("LiveRailFeeder: empty timeframe")
        self._symbol = symbol
        self._timeframe = timeframe
        self._bars: list[ClosedBar] = []
        self._warmup = int(required_warmup_rows())
        self._last_features: dict[str, float] | None = None
        self._last_bar_features: dict[str, float] | None = None
        self._last_context: dict | None = None
        self._features_for_n = -1
        self._crt_shadow = crt_shadow
        self._strategy_frame = (None, {}, {}, {})

    @property
    def warmup_rows(self) -> int:
        return self._warmup

    def push(self, bar: ClosedBar) -> None:
        bar.validate()
        if bar.symbol != self._symbol:
            raise ValueError(
                f"LiveRailFeeder: symbol {bar.symbol!r} != {self._symbol!r}"
            )
        self._bars.append(bar)
        self._features_for_n = -1
        self._last_features = None
        self._last_bar_features = None
        self._last_context = None
        self._strategy_frame = (None, {}, {}, {})
        if self._crt_shadow is not None:
            # Every bar reaches the shadow engine, warmup included (its driver skips warmup
            # itself). Its `bar_features` are this bar's pipeline row read through
            # BarFeatureFrame, the backtest's own per-bar authority; None inside the pipeline
            # warmup, exactly as the backtest's frame has no row there.
            self._ensure_features()
            self._crt_shadow.on_bar(bar.candle, self._last_bar_features)

    def ready(self) -> bool:
        self._ensure_features()
        return self._last_features is not None

    def as_trade_data(
        self,
        bar: ClosedBar,
        portfolio_state: Mapping[str, Any],
    ) -> dict[str, Any]:
        if not self.ready():
            raise RuntimeError(
                f"LiveRailFeeder.as_trade_data before ready "
                f"(n={len(self._bars)} warmup={self._warmup})"
            )
        to_dict = getattr(portfolio_state, "to_ultron_dict", None)
        if callable(to_dict):
            portfolio_state = to_dict()
        last = self._bars[-1]
        if bar.candle.timestamp != last.candle.timestamp:
            raise ValueError(
                "LiveRailFeeder.as_trade_data: bar is not the last pushed bar "
                "(fail-closed — do not join features from a different close)"
            )
        assert self._last_features is not None
        out: dict[str, Any] = {
            "symbol": self._symbol,
            "timeframe": self._timeframe,
            "timestamp": bar.candle.timestamp,
            "open": float(bar.candle.open),
            "high": float(bar.candle.high),
            "low": float(bar.candle.low),
            "close": float(bar.candle.close),
            "volume": float(bar.candle.volume),
        }
        for key in _PORTFOLIO_KEYS:
            if key not in portfolio_state:
                raise KeyError(
                    f"LiveRailFeeder: portfolio_state missing {key!r} (no silent default)"
                )
            out[key] = portfolio_state[key]
        if _FRAG2_KEY not in portfolio_state:
            raise KeyError(
                "LiveRailFeeder: portfolio_state missing 'positions' (FRAG-2; no silent default)"
            )
        out[_FRAG2_KEY] = portfolio_state[_FRAG2_KEY]
        for name, value in self._last_features.items():
            out[name] = value
        # Strategy-facing context (bands, swing prices, zone bounds, active levels) rides BESIDE the
        # canonical features as its own typed envelope; FeatureStore replaces the flat dict, so a
        # flat copy here would be dropped (SB-02). Absent only when the pipeline produced none.
        if self._last_context is not None:
            out[STRATEGY_CONTEXT_KEY] = self._last_context
        if self._crt_shadow is not None:
            # The stop the backtest's ExecutionEngine would place now, per trade direction,
            # or the reason it cannot (consumed by the hook's live_sl_anchor=crt_engine_stop).
            out[CRT_SHADOW_KEY] = {
                d: dict(zip(("stop", "reason"), self._crt_shadow.stop_for(d))) for d in (1, -1)
            }
        missing = [k for k in REQUIRED_LIVE_TRADE_DATA_KEYS if k not in out]
        if missing:
            raise KeyError(
                f"LiveRailFeeder: missing required live trade_data keys: {missing}. "
                "Zero-fill is forbidden."
            )
        return out

    def _ensure_features(self) -> None:
        if self._features_for_n == len(self._bars):
            return
        self._features_for_n = len(self._bars)
        self._last_features = None
        self._last_context = None
        # finalize() drops the first warmup rows — need strictly more than warmup.
        if len(self._bars) <= self._warmup:
            return
        frame = self._bars_to_frame()
        # 2026-10-21: FeaturePipeline no longer falls back to UTC days on an untagged frame;
        # tag it with the rail's symbol so the instrument's market calendar is used.
        frame.attrs["instrument"] = self._symbol
        if self._volume_is_mt5_tick_count():
            frame.attrs.update(volume_basis="MT5_BAR_TICK_COUNT", source_binding_verified=True)
        pipeline = FeaturePipeline(frame, timeframe=self._timeframe)
        enriched, _vectors = pipeline.run()
        if len(enriched) == 0:
            logger.warning(
                "LIVE_RAIL: FeaturePipeline produced 0 rows after n=%d warmup=%d",
                len(self._bars), self._warmup,
            )
            return
        last_row = enriched.iloc[-1]
        self._strategy_frame = (
            _vectors,
            {ts.strftime("%Y-%m-%d %H:%M:%S"): i
             for i, ts in enumerate(pd.to_datetime(enriched["timestamp"]))},
            {name: enriched[name].to_numpy() if name in enriched else None
             for name in ("displacement_flag", "retest_flag", "rsi_state")},
            context_arrays(enriched, pipeline._fp_cfg["swing_window"]),
        )
        features = build_features(last_row)
        features[_HOOK_MACD_ALIAS] = float(features["macd_hist_z"])
        self._last_features = features
        # context_for_row rejects a negative index, so address the last row explicitly.
        self._last_context = build_context(
            context_for_row(
                context_arrays(enriched, pipeline._fp_cfg["swing_window"]), len(enriched) - 1),
            instrument=self._symbol, timeframe=self._timeframe,
            timestamp=self._bars[-1].candle.timestamp,
        )
        if self._crt_shadow is not None:
            from features.bar_feature_frame import BarFeatureFrame
            self._last_bar_features = BarFeatureFrame.from_enriched(
                enriched, _vectors).for_candle(self._bars[-1].candle)

    def install_strategy_features(self, runner, candle) -> None:
        """The complete closed-prefix feature frame for the shared strategy walk."""
        from runtime.strategy_order_boundary import install_feature_frame
        self._ensure_features()
        if (len(self._bars) > self._warmup
                and candle.timestamp.strftime("%Y-%m-%d %H:%M:%S") not in self._strategy_frame[1]):
            raise RuntimeError("canonical live feature row is unavailable for this closed candle")
        install_feature_frame(runner, candle, self._strategy_frame)

    def _volume_is_mt5_tick_count(self) -> bool:
        """True only when every bar in the window is a native MT5 candle.

        Candle volume there is MqlRates.tick_volume (FM-089), the basis `volume_ratio_valid`
        requires. Other venues, and bars BarBuilder summed from ticks (n_ticks > 0), stay
        unverified, so the planner keeps refusing them. One foreign bar taints the window.
        """
        return all(b.venue is DataVenue.MT5_CANDLES and b.n_ticks == 0 for b in self._bars)

    def _bars_to_frame(self) -> pd.DataFrame:
        rows = []
        for bar in self._bars:
            c = bar.candle
            rows.append({
                "timestamp": c.timestamp,
                "open": float(c.open),
                "high": float(c.high),
                "low": float(c.low),
                "close": float(c.close),
                "volume": float(c.volume),
            })
        frame = pd.DataFrame(rows)
        # The pipeline's timestamp contract is canonical UTC WITHOUT a zone (what corpus_store
        # emits); the instrument calendar localizes it itself. A tz-aware column raised there.
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_convert(None)
        return frame
