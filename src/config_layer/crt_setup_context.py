"""crt_setup_context.py — the one owner of a CRT setup's structural memory (CH-crt-combined-constructor B2).

Before this, the setup a CRT episode is built from (frozen range, sweep, displacement, retest,
shadow memory, entry indices and timestamps) lived as loose fields on ``EngineState``, and the
CRTStateResolver kept its own copy. ``SetupContext`` is that memory as one object. The engine's
``EngineState`` holds exactly one ``SetupContext`` (``state.setup``) and exposes each field under
its old attribute name, so every existing reader and writer goes to the same storage.

What is NOT here, on purpose:
  * the state track (``current_state``) — shared with the position lifecycle (EXECUTION /
    RESOLUTION), which belongs to the execution service;
  * ATR (``atr_abs``) — an input from its producer, not setup memory;
  * the trade, risk score, soft-confirmation window and feature caches — execution services.

Field names and defaults are the engine's, unchanged (byte-identical behaviour).
"""
from __future__ import annotations

from dataclasses import dataclass, fields
from datetime import datetime
from typing import Any, Optional

from config_layer.state_identity import Direction


@dataclass
class SetupContext:
    # M15 structural liquidity range (sweep envelope). Not HTFBuilder, not ParentRange.
    active_range:        Optional[Any] = None        # Range
    sweep_event:         Optional[Any] = None        # SweepEvent
    direction:           Direction = Direction.NONE
    displacement_candle: Optional[Any] = None        # Candle
    retest_candle:       Optional[Any] = None        # Candle
    retest_candle_index: int = 0                     # [PATCH 6] for decay calculation
    _displacement_entry_idx: int = 0                 # candle_index when DISPLACEMENT was entered
    # Phase 1 — shadow displacement memory (survives one HTF reset, expires after TTL)
    pending_displacement_candle:         Optional[Any] = None   # Candle
    pending_displacement_dir:            Direction     = Direction.NONE
    pending_displacement_ttl:            int           = 0
    pending_displacement_source_htf:     str           = ""
    pending_displacement_formed_idx:     int           = 0
    pending_displacement_age_at_reset:   int           = 0
    pending_displacement_reason_created: str           = ""
    # candle.index of the bar that CREATED the shadow memory; the RANGE-branch TTL countdown
    # skips that bar (F-068, [DEADLOCK FIX] fall-through).
    pending_displacement_created_idx:    int           = 0
    # Phase 2b — True from SHADOW_EXPANSION_CONFIRMED until reset.
    _came_from_shadow:                   bool          = False
    # Phase 3a/3b — when EXPANSION was entered (candidate age, hour-based TTL).
    _expansion_entry_idx:                int           = 0
    _expansion_entry_ts:                 Optional[datetime] = None
    # Phase 4b — HTF alignment of the pending displacement at shadow expansion; None for normal.
    _shadow_htf_alignment:               Optional[bool] = None


#: Attribute names EngineState forwards to its SetupContext.
SETUP_FIELDS: tuple[str, ...] = tuple(f.name for f in fields(SetupContext))


def install_setup_delegation(cls: type) -> type:
    """Give ``cls`` (a dataclass with a ``setup: SetupContext`` field) the setup fields as
    properties that read and write ``self.setup``, and an ``__init__`` that still accepts them
    as keyword arguments (``EngineState(active_range=..., direction=...)``)."""
    for name in SETUP_FIELDS:
        if name in getattr(cls, "__dataclass_fields__", {}):
            raise TypeError(f"{cls.__name__}.{name} is both a field and a setup field")

        def _get(self, _n=name):
            return getattr(self.setup, _n)

        def _set(self, value, _n=name):
            setattr(self.setup, _n, value)

        setattr(cls, name, property(_get, _set, doc=f"SetupContext.{name}"))

    generated_init = cls.__init__

    def __init__(self, *args, **kwargs):
        setup_kwargs = {k: kwargs.pop(k) for k in list(kwargs) if k in SETUP_FIELDS}
        generated_init(self, *args, **kwargs)
        for k, v in setup_kwargs.items():
            setattr(self.setup, k, v)

    __init__.__doc__ = generated_init.__doc__
    cls.__init__ = __init__
    return cls
