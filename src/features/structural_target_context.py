"""Exact structural target prices and causal provenance, outside model vectors.

Registered FM-149..152 readers own source-price selection. This module only joins
their prices to source identity and the first observation at which they are known.
The enclosing strategy-context envelope owns instrument/timeframe/bar admission.
"""
from __future__ import annotations

import hashlib
import json
import math
from numbers import Real
from typing import Mapping, Optional

import pandas as pd


EXACT_LEVEL_NAMES = ("pdh_level", "pdl_level", "eqh_level", "eql_level")
REJECTION_TARGET_NAMES = ("rejection_bull_zone", "rejection_bear_zone")
TARGET_CONTEXT_SCHEMA = {name: "price" for name in EXACT_LEVEL_NAMES}
TARGET_FM = dict(zip(EXACT_LEVEL_NAMES, ('FM-149', 'FM-150', 'FM-151', 'FM-152')))
TARGET_FM.update({name: 'FM-142' for name in REJECTION_TARGET_NAMES})
TARGET_PROFILE = 'exact-structural-source-price-v2'
_TARGET_CONTRACTS = None


def target_contract(prefix: str) -> dict:
    """Current identity selection; historical definitions cannot silently serve as current."""
    global _TARGET_CONTRACTS
    if _TARGET_CONTRACTS is None:
        from features.registry import load_ontology
        from features.registry.semantic_contracts import iter_identities, definition_hash
        _TARGET_CONTRACTS = {s['id']: {'fm_id': s['id'], 'revision': str(s['version']),
                                     'definition_hash': definition_hash(s)}
                             for _, _, s in iter_identities(load_ontology())}
    return {**_TARGET_CONTRACTS[TARGET_FM[prefix]], 'origin': 'CURRENT',
            'units': 'price', 'profile': TARGET_PROFILE}


def _target_identity(prefix, price, formed, instrument, timeframe, source_bounds):
    packet = ['exact-target-v2', instrument, timeframe, prefix, formed.isoformat(),
              float(price).hex(), target_contract(prefix),
              None if source_bounds is None else [float(edge).hex() for edge in source_bounds]]
    return hashlib.sha256(json.dumps(packet, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
for _name in EXACT_LEVEL_NAMES + REJECTION_TARGET_NAMES:
    TARGET_CONTEXT_SCHEMA.update({
        _name + "_id": "id",
        _name + "_formed_at": "timestamp",
        _name + "_available_at": "timestamp",
        _name + "_observed_at": "timestamp",
        **{_name + '_' + key: 'id' for key in
           ('fm_id', 'revision', 'definition_hash', 'origin', 'units', 'profile', 'instrument', 'timeframe')},
    })
TARGET_CONTEXT_COLUMNS = tuple(TARGET_CONTEXT_SCHEMA)


def target_timestamp(value) -> Optional[pd.Timestamp]:
    """Canonical UTC time; numeric timestamps are not an admitted provenance encoding."""
    if value is None or isinstance(value, (Real, bool)):
        return None
    try:
        stamp = pd.Timestamp(value)
        if pd.isna(stamp):
            return None
        return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    except (ValueError, TypeError, OverflowError):
        return None


def available_target_price(features: Mapping[str, object], prefix: str, price_key: str,
                           bar_timestamp, *, instrument: str, timeframe: str) -> Optional[float]:
    """Read a finite positive source price only with valid, causal provenance.

    Missing/invalid evidence makes this candidate unavailable; another valid target
    may still qualify. Compressed distance slots are never a fallback.
    """
    price = features.get(price_key)
    identity = features.get(prefix + "_id")
    if isinstance(price, bool) or not isinstance(price, Real):
        return None
    price = float(price)
    if not math.isfinite(price) or price <= 0 or not isinstance(identity, str) or not identity:
        return None
    formed = target_timestamp(features.get(prefix + "_formed_at"))
    available = target_timestamp(features.get(prefix + "_available_at"))
    cutoff = target_timestamp(bar_timestamp)
    observed = target_timestamp(features.get(prefix + '_observed_at'))
    if (formed is None or available is None or cutoff is None or observed is None
            or not formed <= available <= observed == cutoff):
        return None
    expected = {**target_contract(prefix), 'instrument': instrument, 'timeframe': timeframe}
    if not instrument or not timeframe or any(features.get(prefix + '_' + k) != v for k,v in expected.items()):
        return None
    bounds = None
    if prefix in REJECTION_TARGET_NAMES:
        bounds = [features.get(prefix + '_high'), features.get(prefix + '_low')]
        if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) for v in bounds):
            return None
        if bounds[0] < bounds[1] or price != (bounds[0] if prefix == 'rejection_bull_zone' else bounds[1]):
            return None
    if identity != _target_identity(prefix,price,formed,instrument,timeframe,bounds):
        return None
    return price


class ExactTargetPublisher:
    """Per-pipeline-run causal publication; no global or cross-instrument state."""

    def __init__(self, instrument: str, timeframe: str):
        # Deferred to avoid a registry -> strategy_context -> this module import cycle.
        from features.fm_resolve import resolve_fm_callable

        self.instrument, self.timeframe = instrument, timeframe
        self._prices = {name: resolve_fm_callable(fid) for name, fid in zip(
            EXACT_LEVEL_NAMES, ("FM-149", "FM-150", "FM-151", "FM-152"))}
        self._available = {}

    def _record(self, out, prefix, price, source_time, as_of, price_key=None, source_bounds=None):
        formed = target_timestamp(source_time)
        if price is None or formed is None or not formed <= as_of:
            return
        price = float(price)
        if not math.isfinite(price) or price <= 0:
            return
        identity = _target_identity(prefix,price,formed,self.instrument,self.timeframe,source_bounds)
        available = self._available.setdefault(identity, as_of.isoformat())
        if price_key is not None:
            out[price_key] = price
        out.update({prefix + "_id": identity, prefix + "_formed_at": formed.isoformat(),
                    prefix + "_available_at": available, prefix + '_observed_at': as_of.isoformat(),
                    **{prefix + '_' + k: v for k,v in target_contract(prefix).items()},
                    prefix + '_instrument': self.instrument, prefix + '_timeframe': self.timeframe})

    def publish(self, window, k, atr_price, closed_parents, zone_values) -> dict[str, object]:
        from features.smc.levels import find_equal_clusters
        from features.smc.rejection import find_live_rejection_blocks

        if not self.instrument or not window:
            return {}  # Do not invent instrument identity for anonymous synthetic frames.
        as_of = target_timestamp(window[-1].timestamp)
        if as_of is None:
            raise ValueError("exact targets require a valid observation timestamp")
        times = {bar.index: bar.timestamp for bar in window}
        out = {}
        if closed_parents:
            for name in ("pdh_level", "pdl_level"):
                self._record(out, name, self._prices[name](closed_parents),
                             closed_parents[-1].timestamp, as_of, name)
        selected = find_equal_clusters(window, k, atr_price)
        for name, point in zip(("eqh_level", "eql_level"), selected):
            price = self._prices[name](window, k, atr_price)
            if point is not None:
                if price != point.price:
                    raise ValueError("registered cluster price disagrees with its source finder")
                self._record(out, name, price, times.get(point.index), as_of, name)
        bull, bear = find_live_rejection_blocks(window, k)
        for prefix, zone, edge in (("rejection_bull_zone", bull, "high"),
                                    ("rejection_bear_zone", bear, "low")):
            if zone is not None:
                price = zone_values.get(prefix + "_" + edge)
                if price != getattr(zone, edge):
                    raise ValueError("registered rejection edge disagrees with its source finder")
                self._record(out, prefix, price, times.get(zone.formed_at_index), as_of,
                             source_bounds=(zone.high, zone.low))
        return out
