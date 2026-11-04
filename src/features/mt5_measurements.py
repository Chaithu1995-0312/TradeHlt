"""Exact MT5 measurement bindings; raw observations are not freshness certificates.

This adapter accepts terminal return values, never connects or places orders.  Native
bar tick count, last-deal volume, real bar quantity and order lots remain distinct.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import math
from pathlib import Path
import json
from typing import Any, Mapping
from zoneinfo import ZoneInfo

CONTRACT_ID = "MT5-TERMINAL-FIELDS-V2"
_CONTRACT_PATH = Path(__file__).resolve().parents[2] / "configs/formulas/mt5_measurement_contract.json"


def terminal_contract() -> dict:
    """The single declared native-field/unit authority for this transport revision."""
    contract = json.loads(_CONTRACT_PATH.read_text(encoding='utf-8'))
    if contract['contract_id'] != CONTRACT_ID:
        raise ValueError('terminal measurement transport contract revision drift')
    return contract


def spread_price(bid: float, ask: float) -> float:
    if not all(math.isfinite(x) for x in (bid, ask)) or bid <= 0 or ask < bid:
        return math.nan
    return ask - bid


def spread_points(bid: float, ask: float, point: float) -> float:
    return spread_price(bid, ask) / point if math.isfinite(point) and point > 0 else math.nan


@dataclass(frozen=True)
class Measurement:
    fm_id: str
    field: str
    value: Any
    valid: bool
    reason: str
    source_field: str
    units: str
    source_time_msc: int | None
    available_at: str
    sequence: int
    normalized_time_utc: str | None
    clock_profile_id: str | None
    definition_revision: int
    definition_hash: str
    origin: str
    symbol: str
    server: str
    measurement_profile: str


@dataclass(frozen=True)
class TerminalClockProfile:
    """Explicit route admission, never inferred from quote/receipt differences.

    A broker policy URL alone is not native-field proof. ``mapping_evidence`` must
    identify the separately adjudicated native-field evidence. Unknown historical
    coverage is refused outside the profile's UTC validity interval.
    """
    profile_id: str
    server: str
    native_field: str
    basis: str
    valid_from_utc: datetime
    valid_until_utc: datetime
    mapping_evidence: str

    def normalize(self, raw_ms: int, *, server: str, native_field: str) -> datetime:
        if (not self.profile_id or not self.mapping_evidence or self.server != server
                or self.native_field != native_field):
            raise ValueError("clock profile does not admit this native route")
        if any(t.tzinfo is None or t.utcoffset() is None
               for t in (self.valid_from_utc, self.valid_until_utc)):
            raise ValueError("clock validity must be timezone-aware")
        if self.valid_from_utc >= self.valid_until_utc:
            raise ValueError("clock validity interval must be positive")
        native = datetime.fromtimestamp(raw_ms / 1000, timezone.utc)
        if self.basis == 'UTC':
            candidates = [native]
        elif self.basis == 'ICMARKETS_SERVER_WALL_US_DST':
            if self.server != 'ICMarketsSC-Demo':
                raise ValueError("broker clock profile is server-specific")
            from datetime import timedelta
            candidates = []
            for hours in (2, 3):
                candidate = native - timedelta(hours=hours)
                dst = candidate.astimezone(ZoneInfo('America/New_York')).dst()
                if hours == (3 if dst and dst.total_seconds() else 2):
                    candidates.append(candidate)
        else:
            raise ValueError("unsupported clock basis")
        if len(candidates) != 1:
            raise ValueError("ambiguous/nonexistent broker wall-clock observation")
        result = candidates[0]
        if not self.valid_from_utc <= result < self.valid_until_utc:
            raise ValueError("clock evidence does not cover observation")
        return result


def _dict(value: Any) -> dict:
    if value is None:
        return {}
    return dict(value._asdict() if hasattr(value, "_asdict") else value)


def bind_terminal_snapshot(
    tick: Mapping | Any, symbol_info: Mapping | Any, *, symbol: str, server: str,
    received_at: datetime, sequence: int, max_quote_age_seconds: float,
    max_future_skew_seconds: float, bar: Mapping | None = None,
    bar_closed: bool = False,
    clock_profile: TerminalClockProfile | None = None,
    bar_clock_profile: TerminalClockProfile | None = None,
    bar_period_seconds: int | None = None,
) -> dict:
    """Bind a single observation without changing its clock or inventing trade data.

    Freshness parameters are required policy inputs. Equal-ms observations are kept
    by sequence; repeated Last volume is state, never added as a trade increment.
    Passing a bar asserts its CLOSED provenance; its own timing is retained.
    """
    if received_at.tzinfo is None or received_at.utcoffset() is None:
        raise ValueError("received_at must be timezone-aware")
    if type(sequence) is not int or sequence < 0:
        raise ValueError("sequence must be a nonnegative integer")
    if not symbol or not server:
        raise ValueError("exact symbol and broker/server are required")
    if not math.isfinite(max_quote_age_seconds) or max_quote_age_seconds <= 0:
        raise ValueError("max_quote_age_seconds must be positive")
    if not math.isfinite(max_future_skew_seconds) or max_future_skew_seconds < 0:
        raise ValueError("max_future_skew_seconds must be nonnegative")
    t, s, b = _dict(tick), _dict(symbol_info), _dict(bar)
    received = received_at.astimezone(timezone.utc)
    raw_ms = t.get("time_msc")
    age = None
    reason = "SOURCE_UNAVAILABLE"
    normalized = None
    if isinstance(raw_ms, (int, float)) and math.isfinite(raw_ms) and raw_ms > 0:
        if clock_profile is None:
            reason = "CLOCK_PROFILE_UNVERIFIED"
        else:
            try:
                normalized = clock_profile.normalize(int(raw_ms), server=server, native_field='MqlTick.time_msc')
                age = (received - normalized).total_seconds()
                reason = ("CLOCK_CONFLICT" if age < -max_future_skew_seconds else
                          "STALE_QUOTE" if age > max_quote_age_seconds else "OK")
            except ValueError:
                reason = 'CLOCK_PROFILE_UNVERIFIED'
    source_ms = int(raw_ms) if isinstance(raw_ms, (int, float)) and math.isfinite(raw_ms) and raw_ms > 0 else None
    native_seconds = t.get('time')
    if source_ms is not None and (isinstance(native_seconds, bool)
            or not isinstance(native_seconds, (int,float)) or not math.isfinite(native_seconds)
            or int(native_seconds) != source_ms // 1000):
        reason = 'TICK_TIMESTAMP_CONFLICT'
    normalized_bar = None
    if b and bar_clock_profile is not None:
        bt = b.get('time')
        if isinstance(bt, (int, float)) and math.isfinite(bt) and bt > 0:
            try:
                normalized_bar = bar_clock_profile.normalize(int(bt * 1000), server=server, native_field='MqlRates.time')
            except ValueError:
                pass  # explicit refusal below; the raw observation is retained
    mode = {0: "BID", 1: "LAST"}.get(s.get("chart_mode"), "UNKNOWN")
    values = {
        "bid": t.get("bid"), "ask": t.get("ask"), "last": t.get("last"),
        "bar_open": b.get("open"), "bar_high": b.get("high"),
        "bar_low": b.get("low"), "bar_close": b.get("close"),
        "bar_tick_count": b.get("tick_volume"), "bar_trade_volume": b.get("real_volume"),
        "last_deal_volume_integer": t.get("volume"),
        "last_deal_volume_precise": t.get("volume_real"),
        "tick_time_s": t.get("time"), "tick_time_ms": raw_ms,
        "tick_changed_mask": t.get("flags"), "bar_open_time": b.get("time"),
        "terminal_chart_mode": mode, "spread_points_reported": s.get("spread"),
        "bar_spread_points": b.get("spread"), "price_point": s.get("point"),
        "trade_tick_size": s.get("trade_tick_size"),
        "contract_size": s.get("trade_contract_size"),
        "session_deal_count": s.get("session_deals"),
        "session_trade_volume": s.get("session_volume"),
        "source_origin": {"server": server, "symbol": symbol,
                          "calc_mode": s.get("trade_calc_mode"),
                          "profit_currency": s.get("currency_profit")},
    }
    for side in ("bid", "ask", "last"):
        for edge in ("high", "low"):
            values[f"day_{side}_{edge}"] = s.get(side + edge)
    for key in ("volumehigh", "volumelow", "volumehigh_real", "volumelow_real"):
        values["day_" + key] = s.get(key)
    for edge in ("min", "max", "step"):
        values["order_lot_" + edge] = s.get("volume_" + edge)
    bid, ask = t.get("bid"), t.get("ask")
    quote_valid = all(isinstance(x, (float, int)) and math.isfinite(x) for x in (bid, ask))
    price_spread = spread_price(bid, ask) if quote_valid else math.nan
    values["spread_price"] = price_spread
    point = s.get("point")
    from features.formula_registry import compute_derived
    values["spread_points_derived"] = compute_derived("spread_points_derived", bid=bid, ask=ask, point=point) if quote_valid and isinstance(point, (float, int)) else math.nan
    values["spread_fraction"] = price_spread / ((bid + ask) / 2) if quote_valid and bid > 0 and ask >= bid else math.nan
    records = {}
    contract = terminal_contract()
    from features.registry import load_ontology
    from features.registry.semantic_contracts import iter_identities, definition_hash
    identities = {s['id']: s for _, _, s in iter_identities(load_ontology())}
    for spec in contract["fields"]:
        name, fid = spec["canonical_field"], spec["fm_id"]
        identity = identities[fid]
        value = values.get(name)
        why = "OK"
        if value is None or isinstance(value, float) and not math.isfinite(value):
            why = "SOURCE_UNAVAILABLE"
        elif name not in ('terminal_chart_mode','source_origin') and (
                isinstance(value,bool) or not isinstance(value,(int,float))):
            why = 'INVALID_NATIVE_TYPE'
        elif name == "terminal_chart_mode" and mode == "UNKNOWN":
            why = "UNKNOWN_PRICE_BASIS"
        elif name.startswith("bar_"):
            if not bar_closed:
                why = "BAR_NOT_CLOSED"
            elif normalized_bar is None:
                why = "BAR_CLOCK_PROFILE_UNVERIFIED"
            elif type(bar_period_seconds) is not int or bar_period_seconds <= 0:
                why = "BAR_PERIOD_UNVERIFIED"
            elif normalized_bar.timestamp() + bar_period_seconds > received.timestamp():
                why = "BAR_NOT_CLOSED"
            elif not isinstance(b.get("time"), (int, float)) or not math.isfinite(b['time']) or b['time'] <= 0:
                why = "BAR_TIME_UNAVAILABLE"
            elif name in ("bar_open", "bar_high", "bar_low", "bar_close") and mode == "UNKNOWN":
                why = "UNKNOWN_PRICE_BASIS"
            elif name in ("bar_open", "bar_high", "bar_low", "bar_close") and not (
                all(isinstance(b.get(k), (int, float)) and math.isfinite(b[k]) and b[k] > 0 for k in ('open','high','low','close'))
                and b['low'] <= min(b['open'], b['close']) <= max(b['open'], b['close']) <= b['high']):
                why = "INVALID_BAR_GEOMETRY"
            elif name == "bar_tick_count" and (value < 0 or int(value) != value):
                why = "INVALID_TICK_COUNT"
            elif name == "bar_trade_volume" and value < 0:
                why = "INVALID_TRADE_QUANTITY"
            elif name == "bar_trade_volume" and value == 0:
                why = "TRADE_VOLUME_COVERAGE_UNESTABLISHED"
        elif name in ("last", "last_deal_volume_integer", "last_deal_volume_precise") and (
                not isinstance(t.get('last'),(int,float)) or not math.isfinite(t['last']) or t['last'] <= 0 or value <= 0):
            why = "LAST_DEAL_UNAVAILABLE"
        elif name == 'last_deal_volume_integer' and int(value) != value:
            why = 'INVALID_INTEGER_DEAL_VOLUME'
        elif name in ('price_point','trade_tick_size','contract_size','order_lot_min','order_lot_max','order_lot_step') and value <= 0:
            why = 'INVALID_SYMBOL_SPECIFICATION'
        elif name in ("last", "last_deal_volume_integer", "last_deal_volume_precise") and reason != "OK":
            why = reason
        elif name.startswith("day_"):
            why = "DAY_RESET_BASIS_UNVERIFIED"
        elif name in ("session_deal_count", "session_trade_volume"):
            why = "SESSION_COVERAGE_UNVERIFIED"
        elif name in ("bid", "ask", "spread_price", "spread_points_derived", "spread_fraction"):
            why = reason if reason != "OK" else ("INVALID_QUOTE" if not math.isfinite(price_spread) else "OK")
        elif name in ("tick_time_s", "tick_time_ms", "tick_changed_mask"):
            why = reason
        if isinstance(value, float) and not math.isfinite(value):
            value = None
        observed_ms = int(b['time'] * 1000) if name.startswith('bar_') and isinstance(b.get('time'), (int,float)) and math.isfinite(b['time']) else source_ms
        records[fid] = asdict(Measurement(fid, name, value, why == "OK", why,
                                         spec["terminal_source"], spec["unit"],
                                         observed_ms,
                                         received.isoformat(), sequence,
                                         (normalized_bar.isoformat() if normalized_bar else None) if name.startswith('bar_')
                                         else (normalized.isoformat() if normalized else None),
                                         (bar_clock_profile.profile_id if bar_clock_profile else None) if name.startswith('bar_')
                                         else (clock_profile.profile_id if clock_profile else None),
                                         identity['version'], definition_hash(identity), 'CURRENT', symbol, server,
                                         f'{CONTRACT_ID}:{mode}:{"BAR_" + str(bar_period_seconds) if name.startswith("bar_") else "TICK_STATE"}'))
    return {"contract_id": CONTRACT_ID, "symbol": symbol, "server": server,
            "received_at_utc": received.isoformat(), "sequence": sequence,
            "chart_basis": mode, "volume_basis": "MT5_BAR_TICK_COUNT",
            "quote_status": reason if reason != 'OK' or math.isfinite(price_spread) else 'INVALID_QUOTE',
            "source_clock_status": reason,
            "clock_profile_id": clock_profile.profile_id if clock_profile else None,
            "normalized_tick_time_utc": normalized.isoformat() if normalized else None,
            "normalized_bar_open_utc": normalized_bar.isoformat() if normalized_bar else None,
            "normalized_tick_age_seconds": age,
            "raw_tick_age_seconds": received.timestamp() - source_ms / 1000 if source_ms else None,
            "raw_tick": t, "raw_symbol_info": s, "raw_bar": b,
            "trade_increment_inferred": False, "records": records}
