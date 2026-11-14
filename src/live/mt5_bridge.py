"""
mt5_bridge.py
================================================================================
MT5Bridge — MetaTrader 5 order execution bridge.

Optional dependency: MetaTrader5. If unavailable, dry-run mode is enforced
automatically (fail-open per CONVENTIONS.md). MT5 orders are a side-effect;
never block the decision pipeline on MT5 availability.

Supported operations
--------------------
  send_order      — market order with SL and TP
  close_position  — close an open position by ticket number
  get_account_info — account balance/equity/margin snapshot

Config section: live_integration.mt5 in production JSON.

EPIC-84 (user rule 2026-09-28): every key this class reads is DECLARED in
``live_integration.mt5``. There is no code default and no fallback — a missing key
raises ``ConfigKeyMissingError`` at construction (fail closed). The values are the
literals that ran before the migration, now declared in the registry.

MT5 deviation: max price deviation in points for market orders.
MT5 magic:     unique EA identifier to distinguish our orders.
================================================================================
"""

from __future__ import annotations

import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from config_layer.production_config import get_prod_section   # type: ignore
from config_layer.strict_config import require, require_all     # type: ignore
from utils.logging_config import get_flow_logger               # type: ignore

logger = get_flow_logger("LIVE_HOOK")

try:
    import MetaTrader5 as _mt5  # type: ignore[import]
    _MT5_AVAILABLE = True
except ImportError:
    _mt5 = None  # type: ignore[assignment]
    _MT5_AVAILABLE = False


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


from uat.safety_state import guarded_entry


class MT5Bridge:
    """
    Submits orders to MetaTrader 5 via the MetaTrader5 Python package.

    Fail-open: if MetaTrader5 is not installed or MT5 terminal is not running,
    all operations log a WARNING and return None/False without raising.
    dry_run=True logs the intended order without placing it — safe for UAT.

    Config keys (live_integration.mt5) — ALL DECLARED, no code defaults
    -------------------------------------------------------------------
    enabled       bool   — master on/off switch
    dry_run       bool   — log only, no actual orders (true in prod until live)
    magic         int    — EA magic number to tag our orders
    deviation     int    — max price deviation in points
    slippage      int    — slippage tolerance in points
    lot_min       float  — minimum lot size
    lot_max       float  — maximum lot size
    """

    #: Every key this class reads from `live_integration.mt5` (EPIC-84: declared once).
    _CFG_KEYS = ("enabled", "dry_run", "magic", "deviation", "slippage", "lot_min", "lot_max",
                 "max_quote_age_seconds", "max_future_skew_seconds")
    #: Config section holding the keys above.
    _CFG_SECTION = "live_integration.mt5"

    # MT5 order type constants (mirrored here so tests run without MT5 installed)
    _ORDER_BUY  = 0   # mt5.ORDER_TYPE_BUY
    _ORDER_SELL = 1   # mt5.ORDER_TYPE_SELL

    def __init__(
        self,
        enabled: bool = True,
        dry_run: bool = True,
        magic: int = 20260501,
        deviation: int = 20,
        slippage: int = 3,
        lot_min: float = 0.01,
        lot_max: float = 5.0,
        max_quote_age_seconds: float = 30.0,
        max_future_skew_seconds: float = 1.0,
        refuse_new_orders_reason: Optional[str] = None,
    ) -> None:
        # target_state_equation.md C8d.5: the active account's firm forbids automated orders
        # (FundedNext Free Trial rule 13). New orders are refused; closing a position is not.
        self._refuse_new_orders_reason = refuse_new_orders_reason
        self._enabled   = enabled
        self._dry_run   = dry_run or not _MT5_AVAILABLE
        self._magic     = magic
        self._deviation = deviation
        self._slippage  = slippage
        self._lot_min   = lot_min
        self._lot_max   = lot_max
        self._max_quote_age_seconds = float(max_quote_age_seconds)
        self._max_future_skew_seconds = float(max_future_skew_seconds)
        if not math.isfinite(self._max_quote_age_seconds) or self._max_quote_age_seconds <= 0:
            raise ValueError("positive max_quote_age_seconds required")
        if not math.isfinite(self._max_future_skew_seconds) or self._max_future_skew_seconds < 0:
            raise ValueError("nonnegative max_future_skew_seconds required")
        self._connected = False

        if not _MT5_AVAILABLE:
            logger.warning(
                "MT5Bridge: MetaTrader5 package not installed — dry_run enforced."
            )

    @classmethod
    def from_prod_config(cls) -> "MT5Bridge":
        """Build from the DECLARED ``live_integration.mt5`` section.

        EPIC-84: all seven keys are required and read exactly once; a missing key
        raises ``ConfigKeyMissingError`` naming every key that is absent (the
        message carries section + consumer). No literal fallback is applied.
        """
        section = get_prod_section("live_integration")
        mt5 = require(section, "mt5", section_name="live_integration", consumer="MT5Bridge")
        cfg = require_all(mt5, cls._CFG_KEYS, section_name=cls._CFG_SECTION,
                          consumer="MT5Bridge")
        return cls(
            enabled   = bool(cfg["enabled"]),
            dry_run   = bool(cfg["dry_run"]),
            magic     = int(cfg["magic"]),
            deviation = int(cfg["deviation"]),
            slippage  = int(cfg["slippage"]),
            lot_min   = float(cfg["lot_min"]),
            lot_max   = float(cfg["lot_max"]),
            max_quote_age_seconds=float(cfg["max_quote_age_seconds"]),
            max_future_skew_seconds=float(cfg["max_future_skew_seconds"]),
            refuse_new_orders_reason=cls._firm_refusal(),
        )

    @staticmethod
    def _firm_refusal() -> Optional[str]:
        """C8d.5: a reason to refuse every new order when the active account's firm rules forbid
        automated orders, else None. An account without firm rules is not affected."""
        from core.firm_rules import REASON_NO_AUTOMATION, FirmRules
        firm = FirmRules.from_capital_management(get_prod_section("capital_management"), consumer="MT5Bridge")
        if firm is None or firm.automated_orders_allowed:
            return None
        return f"{REASON_NO_AUTOMATION}: {firm.firm} {firm.program}"

    # ── Connection ─────────────────────────────────────────────────────────────

    def connect(self) -> bool:
        """Initialize MT5 connection. Returns True on success."""
        if not self._enabled:
            self._connected = False
            return False
        if self._dry_run:
            self._connected = True
            return True
        if not _MT5_AVAILABLE:
            return False
        try:
            if _mt5.initialize():
                self._connected = True
                logger.info("MT5Bridge: connected to MetaTrader 5 terminal.")
                return True
            logger.warning("MT5Bridge: mt5.initialize() failed — %s", _mt5.last_error())
            return False
        except Exception as exc:
            logger.warning("MT5Bridge: connection error: %s", exc)
            return False

    def disconnect(self) -> None:
        if _MT5_AVAILABLE and not self._dry_run:
            try:
                _mt5.shutdown()
            except Exception:
                pass
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    # ── Order management ───────────────────────────────────────────────────────

    @guarded_entry
    def send_order(
        self,
        symbol: str,
        action: str,          # "BUY" | "SELL"
        lot_size: float,
        sl_price: float,
        tp_price: float,
        comment: str = "tradelatest",
    ) -> Optional[int]:
        """
        Place a market order.

        Parameters
        ----------
        symbol    MT5 symbol string (e.g. "EURUSD")
        action    "BUY" or "SELL"
        lot_size  Position size in lots (floored to 0.01, capped at lot_max; NaN/<=0/below lot_min refused)
        sl_price  Stop-loss price
        tp_price  Take-profit price
        comment   Order comment (visible in MT5 trade history)

        Returns
        -------
        int ticket number on success, None on failure.
        """
        if not self._enabled:
            logger.debug("MT5Bridge: disabled — order not sent.")
            return None

        if self._refuse_new_orders_reason is not None:
            logger.warning("MT5Bridge: new order refused (%s)", self._refuse_new_orders_reason)
            return None

        if action.upper() not in ("BUY", "SELL"):
            logger.warning("MT5Bridge: invalid order action %s", action)
            return None

        # FR-108 (user decision 2026-10-30, Risk Manager): refuse a bad size, never round it up.
        # NaN/inf, zero, negative or below-minimum sizes send nothing (NaN used to go out as
        # lot_max, because min(lot_max, nan) is lot_max). Oversize is still capped DOWN to
        # lot_max, and the step is floored, the same "never rounded up" rule as UltronRiskGate.
        try:
            lot_size = float(lot_size)
        except (TypeError, ValueError):
            logger.warning("MT5Bridge: refused non-numeric lot size %r", lot_size)
            return None
        if not math.isfinite(lot_size) or lot_size <= 0:
            logger.warning("MT5Bridge: refused invalid lot size %r", lot_size)
            return None
        lot_size = min(self._lot_max, math.floor(lot_size * 100 + 1e-9) / 100)
        if lot_size < self._lot_min:
            logger.warning("MT5Bridge: refused lot size %.4f below lot_min %.2f", lot_size, self._lot_min)
            return None
        order_type = self._ORDER_BUY if action.upper() == "BUY" else self._ORDER_SELL

        logger.info(
            "MT5Bridge: %s %s lot=%.2f sl=%.5f tp=%.5f %s",
            "DRY-RUN" if self._dry_run else "ORDER",
            symbol, lot_size, sl_price, tp_price, action,
        )

        if self._dry_run or not _MT5_AVAILABLE:
            return -1  # sentinel dry-run ticket

        try:
            tick = _mt5.symbol_info_tick(symbol)
            if tick is None:
                logger.warning("MT5Bridge: no tick for symbol %s", symbol)
                return None

            # One tick supplies both quote sides and its timestamp. Never silently
            # reinterpret a future broker timestamp as a fresh executable quote.
            source_ms = getattr(tick, "time_msc", None)
            if source_ms is None or not math.isfinite(source_ms):
                logger.warning("MT5Bridge: unverified tick clock for %s", symbol)
                return None
            age = datetime.now(timezone.utc).timestamp() - source_ms / 1000
            if not -self._max_future_skew_seconds <= age <= self._max_quote_age_seconds:
                logger.warning("MT5Bridge: stale/conflicting quote clock for %s age=%s", symbol, age)
                return None
            if not (math.isfinite(tick.bid) and math.isfinite(tick.ask) and 0 < tick.bid <= tick.ask):
                return None

            price = tick.ask if order_type == self._ORDER_BUY else tick.bid
            request = {
                "action":    _mt5.TRADE_ACTION_DEAL,
                "symbol":    symbol,
                "volume":    lot_size,
                "type":      order_type,
                "price":     price,
                "sl":        sl_price,
                "tp":        tp_price,
                "deviation": self._deviation,
                "magic":     self._magic,
                "comment":   comment,
                "type_time": _mt5.ORDER_TIME_GTC,
                "type_filling": _mt5.ORDER_FILLING_IOC,
            }
            result = _mt5.order_send(request)
            if result is None or result.retcode != _mt5.TRADE_RETCODE_DONE:
                logger.warning(
                    "MT5Bridge: order failed — retcode=%s comment=%s",
                    getattr(result, "retcode", "None"),
                    getattr(result, "comment", ""),
                )
                return None
            ticket = result.order
            logger.info("MT5Bridge: order placed — ticket=%d", ticket)
            return ticket
        except Exception as exc:
            logger.warning("MT5Bridge: send_order error: %s", exc)
            return None

    def close_position(self, ticket: int, symbol: str, lot_size: float) -> bool:
        """
        Close an open position by ticket.

        Returns True on success (or dry-run). False on failure.
        """
        if not self._enabled:
            return False

        logger.info(
            "MT5Bridge: %s close ticket=%d symbol=%s lot=%.2f",
            "DRY-RUN" if self._dry_run else "CLOSE",
            ticket, symbol, lot_size,
        )

        if self._dry_run or not _MT5_AVAILABLE:
            return True

        try:
            pos = _mt5.positions_get(ticket=ticket)
            if not pos:
                logger.warning("MT5Bridge: position ticket=%d not found.", ticket)
                return False

            p = pos[0]
            close_type = self._ORDER_SELL if p.type == self._ORDER_BUY else self._ORDER_BUY
            tick = _mt5.symbol_info_tick(p.symbol)
            price = tick.bid if close_type == self._ORDER_SELL else tick.ask

            request = {
                "action":    _mt5.TRADE_ACTION_DEAL,
                "symbol":    p.symbol,
                "volume":    p.volume,
                "type":      close_type,
                "position":  ticket,
                "price":     price,
                "deviation": self._deviation,
                "magic":     self._magic,
                "comment":   "close:tradelatest",
                "type_time": _mt5.ORDER_TIME_GTC,
                "type_filling": _mt5.ORDER_FILLING_IOC,
            }
            result = _mt5.order_send(request)
            if result is None or result.retcode != _mt5.TRADE_RETCODE_DONE:
                logger.warning(
                    "MT5Bridge: close failed — retcode=%s",
                    getattr(result, "retcode", "None"),
                )
                return False
            logger.info("MT5Bridge: position closed — ticket=%d", ticket)
            return True
        except Exception as exc:
            logger.warning("MT5Bridge: close_position error: %s", exc)
            return False

    def get_measurements(self, symbol: str, *, sequence: int,
                         max_quote_age_seconds: float,
                         max_future_skew_seconds: float, clock_profile=None) -> dict:
        """Read actual terminal fields; never synthesize a dry-run quote or trade.

        Orders, account settings and Market Watch selection are untouched. The
        exact source/server is retained without exposing account login/balance.
        """
        if not _MT5_AVAILABLE:
            return {"status": "SOURCE_UNAVAILABLE", "symbol": symbol}
        terminal = _mt5.terminal_info()
        if terminal is None or not terminal.connected:
            return {"status": "SOURCE_UNAVAILABLE", "symbol": symbol}
        tick = _mt5.symbol_info_tick(symbol)
        spec = _mt5.symbol_info(symbol)
        account = _mt5.account_info()
        if tick is None or spec is None or account is None:
            return {"status": "SOURCE_UNAVAILABLE", "symbol": symbol}
        from features.mt5_measurements import bind_terminal_snapshot
        return bind_terminal_snapshot(
            tick, spec, symbol=symbol, server=account.server,
            received_at=datetime.now(timezone.utc), sequence=sequence,
            max_quote_age_seconds=max_quote_age_seconds,
            max_future_skew_seconds=max_future_skew_seconds,
            clock_profile=clock_profile,
        )

    def get_account_info(self) -> dict:
        """Return account snapshot. Returns empty dict on error."""
        if self._dry_run or not _MT5_AVAILABLE:
            return {"balance": 0.0, "equity": 0.0, "margin": 0.0, "dry_run": True}
        try:
            info = _mt5.account_info()
            if info is None:
                return {}
            return {
                "balance": info.balance,
                "equity":  info.equity,
                "margin":  info.margin,
                "profit":  info.profit,
                "currency": info.currency,
            }
        except Exception as exc:
            logger.warning("MT5Bridge: get_account_info error: %s", exc)
            return {}
