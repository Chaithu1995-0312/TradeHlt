"""
base_strategy.py
================================================================================
BaseStrategy — abstract base class for all 10 strategy modules (S1..S10).

Every concrete strategy:
  1. Subclasses BaseStrategy.
  2. Implements compute(features, candle) -> StrategyResult.
  3. Calls inherited helpers (_get_lot_size, _calc_sl_inr, _calc_tp_inr,
     _no_trade) instead of reimplementing INR risk math.
  4. Loads tunable params via from_prod_config() — no magic numbers.

Config section: "capital_management" in production JSON.
================================================================================
"""

from __future__ import annotations

import math
import sys
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional

# ── Path bootstrap (only needed when run as script) ──────────────────────────
_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from config_layer.production_config import get_prod_section   # type: ignore
from core.position_sizing import (                              # type: ignore
    SPEC_SECTION,
    instrument_spec,
    size_trade_lots,
    stop_round_trip_cost_per_unit,
    usd_quote_pnl_inr,
)
from strategies.strategy_result import StrategyResult          # type: ignore
from utils.logging_config import get_flow_logger               # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")


# ── Config load ──────────────────────────────────────────────────────────────

def load_strategy_cfg(section: str, keys: tuple, consumer: str, config: Optional[dict] = None) -> dict:
    """STRICT read of ``strategy_engine.<section>``: a missing section or key raises, no defaults.

    ``config`` (tests) replaces the production section but is checked against the same keys.
    """
    from config_layer.strict_config import ConfigKeyMissingError, require_all   # type: ignore
    if config is None:
        se = get_prod_section("strategy_engine")
        if section not in se:
            raise ConfigKeyMissingError([section], section="strategy_engine", consumer=consumer)
        config = se[section]
    return require_all(config, keys, section_name=f"strategy_engine.{section}", consumer=consumer)


_CONTEXT_KEYS = ("pattern_weights_version", "pattern_weights", "zone_proximity_radius_atr",
                 "roi_fill_fraction_min", "roi_fill_fraction_max", "legacy_lot_step", "legacy_max_lots",
                 "invalidation_atr_multiple")


class MissingStrategyInput(KeyError):
    """A schema slot a strategy needs is absent from its feature dict (never defaulted)."""


_CONTEXT_CACHE: dict = {}


def load_context_cfg() -> dict:
    """STRICT read of the top-level ``strategy_context`` section (versioned FM-144 pattern weights,
    FM-145 proximity radius). Missing section/key raises."""
    if "cfg" in _CONTEXT_CACHE:            # read once per process, like the strategies' own sections
        return _CONTEXT_CACHE["cfg"]
    from config_layer.strict_config import ConfigKeyMissingError, require_all   # type: ignore
    try:
        cfg = get_prod_section("strategy_context")
    except RuntimeError as exc:
        raise ConfigKeyMissingError(["strategy_context"], section="<root>", consumer="strategies") from exc
    out = require_all(cfg, _CONTEXT_KEYS, section_name="strategy_context", consumer="strategies")
    _CONTEXT_CACHE["cfg"] = out
    return out


def _load_capital_cfg() -> dict:
    cfg = get_prod_section("capital_management")
    if not cfg:
        raise RuntimeError(
            "capital_management section missing from production config. "
            "Add it to configs/production/v1_multi_2026_03.json."
        )
    return cfg


from config_layer.strict_config import require as _strict_require


def _require(cfg: dict, key: str) -> object:
    if key not in cfg:
        raise KeyError(
            f"Required key '{key}' missing from capital_management config section."
        )
    return cfg[key]


_CAPITAL_CFG = _load_capital_cfg()

# Account rules (user 2026-10-21): capital and stop budget of the SELECTED account
# (capital_management.active_account), not total_capital_inr / max_risk_per_trade_inr.
from core.position_sizing import AccountRules as _AccountRules   # type: ignore
_ACCOUNT = _AccountRules.from_capital_management(_CAPITAL_CFG, consumer="base_strategy")
_TOTAL_CAPITAL_INR: float   = _ACCOUNT.capital_inr
_MAX_RISK_PER_TRADE: float  = _ACCOUNT.max_sl_inr
_PIP_VALUE_PER_LOT: dict    = dict(_require(_CAPITAL_CFG, "pip_value_per_lot"))
_USD_TO_INR_RATE: float     = float(_require(_CAPITAL_CFG, "usd_to_inr_rate"))
# F-115: broker contract facts (top-level section, declared per instrument).
# Only instruments with an explicit pip value may use the legacy FX path.
_INSTRUMENT_SPECS: dict     = dict(get_prod_section(SPEC_SECTION) or {})


# ── BaseStrategy ─────────────────────────────────────────────────────────────

class BaseStrategy(ABC):
    """
    Abstract base for all 10 strategy modules.

    Parameters
    ----------
    pair        Instrument symbol (e.g. "EURUSD").
    timeframe   Candle timeframe string (e.g. "H1").
    config      Optional config override; if None, loads from production JSON.
    capital_inr Total capital in INR; defaults to production config value.
    """

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
        capital_inr: float = _TOTAL_CAPITAL_INR,
    ) -> None:
        self.pair        = pair.upper().replace("/", "")  # normalise EUR/USD → EURUSD
        self.timeframe   = timeframe.upper()
        self.capital_inr = capital_inr
        self._cfg        = config or _CAPITAL_CFG
        # A present contract must validate even for a configured FX pair. Otherwise
        # only an explicitly configured pip value permits legacy FX sizing; unknown
        # instruments must declare their contract, never inherit a default pip value.
        self._spec = (
            instrument_spec(_INSTRUMENT_SPECS, self.pair, consumer="BaseStrategy")
            if self.pair in _INSTRUMENT_SPECS or self.pair not in _PIP_VALUE_PER_LOT else None
        )
        self._pip_value = self._resolve_pip_value(self.pair) if self._spec is None else None

    # ── Abstract interface ────────────────────────────────────────────────────

    @abstractmethod
    def compute(self, features: dict, candle: dict) -> StrategyResult:
        """
        Evaluate the current candle + feature vector and return a StrategyResult.

        Parameters
        ----------
        features  35-dim canonical feature dict from FeaturePipeline.
        candle    Raw OHLCV dict: {open, high, low, close, volume, timestamp}.

        Returns
        -------
        StrategyResult — always (use self._no_trade() when conditions not met).
        """

    @property
    @abstractmethod
    def strategy_id(self) -> str:
        """Return strategy code: "S1" .. "S10"."""

    # ── Shared calculation helpers (inherited by all strategies) ─────────────

    def _get_lot_size(self, sl_pips: float, price: Optional[float] = None) -> float:
        """
        ATR-based position sizing: maximum lots before sl_inr exceeds cap.

        lot_size = max_risk_inr / (sl_pips × pip_value_usd × usd_to_inr)

        Returns 0.0 if sl_pips is zero or negative (safe default). ``price`` is the entry
        close; it prices a fraction-of-price fee (``_calc_sl_inr`` uses the same entry).
        """
        if sl_pips <= 0.0:
            return 0.0
        if self._spec is not None:
            # The stop budget is all-in (user 2026-10-29 "Fixed ₹3,000", reconfirmed 2026-11-01):
            # size on the stop distance PLUS the measured round-trip cost of a stop exit, as
            # UltronRiskGate and the backtest journal do. An incomplete cost block refuses to size.
            stop_cost = self._stop_cost_per_unit(price)
            if stop_cost is None:
                return 0.0
            # sl_pips == |entry - sl| * _pips_per_unit(); invert back to the price distance.
            lots, reason = size_trade_lots(
                _MAX_RISK_PER_TRADE, _USD_TO_INR_RATE,
                sl_pips / self._pips_per_unit() + stop_cost, **self._spec,
            )
            if lots is None:
                logger.debug("%s %s sizing rejected: %s", self.strategy_id, self.pair, reason)
                return 0.0
            return lots
        lot_size = _MAX_RISK_PER_TRADE / (sl_pips * self._pip_value * _USD_TO_INR_RATE)
        # FLOOR to the 0.01 step, never round-to-nearest: rounding up could risk MORE than
        # the cap (sl_inr > max -> StrategyResult.validate raised on ~half of signals).
        # Same policy as core.position_sizing.floor_to_lot_step. Epsilon guards exact steps.
        step = self._ctx("legacy_lot_step")
        lot_size = math.floor(lot_size / step + 1e-9) * step     # 1e-9: float guard on exact steps
        # sanity cap (strategy_context.legacy_max_lots)
        return min(lot_size, self._ctx("legacy_max_lots"))

    def _stop_cost_per_unit(self, price: Optional[float] = None) -> Optional[float]:
        """Measured round-trip cost of a stop exit, price units per unit (``instrument_specs``).

        0.0 when the instrument declares no ``round_trip_cost`` block (price distance only, as
        UltronRiskGate); None when a declared block is incomplete or unmeasured, or charges a
        fraction-of-price fee and no ``price`` was given (fail closed).
        """
        try:
            return stop_round_trip_cost_per_unit(_INSTRUMENT_SPECS, self.pair, consumer="BaseStrategy", price=price) or 0.0
        except Exception as exc:   # declared but incomplete/unmeasured
            logger.debug("%s %s sizing cost unpriced: %s", self.strategy_id, self.pair, exc)
            return None

    def _calc_sl_inr(self, entry: float, sl: float, lot_size: float) -> float:
        """INR loss if SL is hit; on the contract path it includes the stop exit's round-trip cost."""
        if self._spec is not None:
            return round(usd_quote_pnl_inr(
                abs(entry - sl) + (self._stop_cost_per_unit(entry) or 0.0),
                self._spec["contract_size"], lot_size, _USD_TO_INR_RATE), 2)
        sl_pips = abs(entry - sl) * self._pips_per_unit()
        return round(sl_pips * lot_size * self._pip_value * _USD_TO_INR_RATE, 2)

    def _calc_tp_inr(self, entry: float, tp: float, lot_size: float) -> float:
        """INR gain if TP is hit."""
        if self._spec is not None:
            return round(usd_quote_pnl_inr(
                abs(tp - entry), self._spec["contract_size"], lot_size, _USD_TO_INR_RATE), 2)
        tp_pips = abs(tp - entry) * self._pips_per_unit()
        return round(tp_pips * lot_size * self._pip_value * _USD_TO_INR_RATE, 2)

    def _contiguous(self, prev_ts, ts, *, across_closures: bool = False) -> bool:
        """True when ``ts`` is the bar right after ``prev_ts`` for this strategy's timeframe.

        ``across_closures=False`` (default): exactly one bar later. A daily break or weekend IS a
        break — for strategies that compare two adjacent bars (the second opens after a possible
        price jump).
        ``across_closures=True``: the next TRADING bar — the instrument's declared market closures
        (``features.market_calendar``: daily break, weekend) are skipped, so an expected closure is
        not a gap; a holiday early close or a missing mid-session bar still is. For rolling windows
        that need consecutive trading bars (S15). A calendar with no closures is exact-one-bar.

        Missing timestamps are NOT contiguous (fail closed): a confirmation that cannot prove
        the two bars are adjacent never fires. Bar size from ``features.calendar_periods.BAR_MINUTES``.
        Timestamps are canonical UTC; a naive one is read as UTC.
        """
        if prev_ts is None or ts is None:
            return False
        import pandas as pd                                          # type: ignore
        from features.calendar_periods import BAR_MINUTES            # type: ignore
        minutes = BAR_MINUTES.get(self.timeframe)
        if minutes is None:
            return False
        try:
            prev, cur = pd.Timestamp(prev_ts), pd.Timestamp(ts)
            if not across_closures:
                return (cur - prev) == pd.Timedelta(minutes=minutes)
            utc = lambda t: (t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t)   # noqa: E731
            from features.market_calendar import calendar_for_instrument   # type: ignore
            return calendar_for_instrument(self.pair).is_consecutive(
                utc(prev).to_pydatetime(), utc(cur).to_pydatetime(), minutes)
        except (TypeError, ValueError):
            return False

    _MAGNITUDE_ENCODER = None

    @classmethod
    def _magnitude_code(cls, name: str, value: float, series=None, *,
                        as_of_index=None, window=None) -> Optional[int]:
        """FM-071/072/073 magnitude band code (0/1/2) via the ontology's MagnitudeStateEncoder;
        None when it cannot be evaluated (e.g. a percentile band without enough history)."""
        if cls._MAGNITUDE_ENCODER is None:
            from features.magnitude_states import MagnitudeStateEncoder   # type: ignore
            BaseStrategy._MAGNITUDE_ENCODER = MagnitudeStateEncoder()
        return BaseStrategy._MAGNITUDE_ENCODER.continuous_to_code(
            name, value, series=series, as_of_index=as_of_index, window=window)

    def _calc_roi(self, entry: float, tp: float, fill_fraction: float = 1.0) -> float:
        """
        Expected ROI as a percentage of capital deployed.

        fill_fraction: 0.4 = conservative (40% of TP distance), 1.0 = full TP.
        """
        if entry <= 0.0:
            return 0.0
        move = abs(tp - entry) * fill_fraction
        return round((move / entry) * 100.0, 2)

    def _finalize(
        self, *, signal: str, intent: str, regime: str, confidence: float, score: float,
        close: float, atr: float, sl_mult: float, tp_rr: float,
        sl: Optional[float] = None, tp: Optional[float] = None,
    ) -> StrategyResult:
        """Shared tail of a strategy: SL/TP geometry, account-sized lots, validated result.

        ``sl = c -/+ atr*sl_mult``; ``tp = c +/- (c - sl)*tp_rr`` (atr in PRICE units, FM-074);
        a structural strategy passes its own ``sl`` / ``tp`` (then sl_mult / tp_rr are unused).
        Lots come from the selected account's stop budget via ``_get_lot_size``. A budget that
        cannot buy the minimum lot is NO_TRADE, never a rounded-up size.
        """
        if sl is None:
            sl = close - atr * sl_mult if signal == "BUY" else close + atr * sl_mult
        if tp is None:
            tp = close + (close - sl) * tp_rr if signal == "BUY" else close - (sl - close) * tp_rr
        lot = self._get_lot_size(self._sl_pips(close, sl), close)
        if lot <= 0.0:
            return self._no_trade(regime)
        result = StrategyResult(
            score=score, intent=intent, regime=regime, signal=signal, confidence=confidence,
            entry=close, sl=sl, tp=tp,
            sl_inr=self._calc_sl_inr(close, sl, lot), tp_inr=self._calc_tp_inr(close, tp, lot),
            roi_min=self._calc_roi(close, tp, self._ctx("roi_fill_fraction_min")),
            roi_max=self._calc_roi(close, tp, self._ctx("roi_fill_fraction_max")),
            strategy_id=self.strategy_id, pair=self.pair, timeframe=self.timeframe,
        )
        result.validate()
        return result

    def _no_trade(self, regime: str = "UNKNOWN") -> StrategyResult:
        """Standard NO_TRADE return — call when conditions are not met."""
        return StrategyResult.no_trade(
            strategy_id=self.strategy_id,
            pair=self.pair,
            timeframe=self.timeframe,
            regime=regime,
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    def _resolve_pip_value(self, pair: str) -> float:
        """The explicitly configured USD pip value per standard lot."""
        return float(_strict_require(
            _PIP_VALUE_PER_LOT, pair,
            section_name="capital_management.pip_value_per_lot", consumer="BaseStrategy",
        ))

    def _pips_per_unit(self) -> float:
        """
        Converts price unit to pips.
        JPY pairs: 1 pip = 0.01 price unit → multiply price diff by 100.
        All others: 1 pip = 0.0001 price unit → multiply price diff by 10,000.
        """
        return 100.0 if self.pair.endswith("JPY") else 10_000.0  # structural: FX pip convention (JPY quotes 2 decimals, others 4)

    @staticmethod
    def _atr_price(features: dict, close: float) -> float:
        """ATR in PRICE units, for SL/TP/range distances.

        The canonical ``atr`` feature (FM-041) is CLOSE-RELATIVE (atr_14_raw / close);
        a price distance needs FM-074 ``atr_absolute`` = ``atr * close`` -- the same
        recovery ``execution_planner`` and ``gate_intelligence`` already use (F-072/F-109).
        Using the relative value as a distance put a gold stop ~$0.0007 from entry (F-115).
        Ratio denominators against other canonical features must keep the relative ``atr``.
        """
        return BaseStrategy._x(features, "atr_relative") * close

    @staticmethod
    def _x(features: dict, key: str) -> float:
        """STRICT read of one schema slot (2026-10-21, user: no defaults in code). A missing slot
        raises MissingStrategyInput; callers treat that strategy's bar as no signal."""
        if key not in features or features[key] is None:
            raise MissingStrategyInput(key)
        value = float(features[key])
        if not math.isfinite(value):
            raise MissingStrategyInput(f"{key}: nonfinite measurement (warmup, missing reference or invalid domain)")
        return value

    @staticmethod
    def _label(features: dict, key: str) -> str:
        """STRICT read of one NAMED schema value (a session label such as ``london``) as text.

        ``_x`` is the numeric read; calling it on a named value raises ValueError (SB-01). A
        missing/None value raises MissingStrategyInput, never an empty label.
        """
        if key not in features or features[key] is None:
            raise MissingStrategyInput(key)
        return str(features[key])

    @staticmethod
    def _ctx(key: str) -> float:
        """A numeric value of the shared ``strategy_context`` config section (strict)."""
        return float(load_context_cfg()[key])

    @staticmethod
    def _trend(features: dict) -> int:
        """The ``trend_bias`` slot as its schema value: +1 bullish, -1 bearish, 0 neutral.

        One keyword, one meaning (user 2026-10-21, D-1): the slot is numeric (``TREND_MAP``).
        A text label here is a caller bug and raises, it is never read as "neutral".
        """
        if "trend_bias" not in features:
            raise MissingStrategyInput("trend_bias")
        v = features["trend_bias"]
        if isinstance(v, str):
            raise ValueError(
                f"trend_bias is the numeric schema slot (+1/-1/0), got the label {v!r}")
        v = float(v)
        return (v > 0.0) - (v < 0.0)

    @staticmethod
    def _bos(features: dict) -> int:
        """The ``break_of_structure`` slot as its schema value: +1 bullish break, -1 bearish, 0 none."""
        v = BaseStrategy._x(features, "break_of_structure")
        return (v > 0.0) - (v < 0.0)

    def _sl_pips(self, entry: float, sl: float) -> float:
        return abs(entry - sl) * self._pips_per_unit()

    def _tp_pips(self, entry: float, tp: float) -> float:
        return abs(tp - entry) * self._pips_per_unit()

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.strategy_id} | {self.pair} {self.timeframe})"
