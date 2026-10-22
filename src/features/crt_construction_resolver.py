"""Opt-in resolver entry into the shared CRT construction path (B5a).

The engine prepares the bar and owns reset, confirmation and position services.
This adapter owns no CRTStateMemory, feature funnel, setup copy or trade model.
Historical feature-only CRTStateResolver callers keep their explicit old path.
Routing through this adapter grants no constructor identity/runtime eligibility.
"""
from __future__ import annotations

from typing import Any
from dataclasses import asdict

from config_layer.crt_construction_inputs import _index
from config_layer.crt_constructor import ConstructionStep, STRUCTURAL_STATES


class SharedResolverError(ValueError):
    """The caller has not prepared a supported shared construction step."""


class SharedCRTStateResolver:
    def __init__(self, host: Any):
        if host.decider != "engine" or host.constructor._host is not host:
            raise SharedResolverError("shared resolver requires the engine's own constructor")
        if not _index(host.state.current_candle_index):
            raise SharedResolverError("shared resolver requires a valid engine bar index")
        self._host = host
        # Sequencing marker only. Binding never replays a bar already prepared
        # at binding time, and reset_to_range never rewinds the engine clock.
        self._last_bar_index = host.state.current_candle_index
        self._last_observation = None  # completed step reference/clock, never setup memory

    @property
    def context(self):
        """The canonical live setup object; no independently advancing memory."""
        return self._host.state.setup

    @property
    def constructor(self):
        return self._host.constructor

    @property
    def state_name(self) -> str:
        return self._host.state.current_state.name

    @property
    def last_step(self):
        return self.constructor.last_step

    def resolve(self, candle: Any, action: dict) -> ConstructionStep:
        """Resolve one prepared structural bar, returning the actual shared step.

        Preparation (index/ATR/features/reset/trade management) belongs to
        process_candle. A failing constructor attempt is not retried on the same
        index because a handler could already have committed part of its work.
        """
        host = self._host
        if host.decider != "engine" or self.constructor._host is not host:
            raise SharedResolverError("shared resolver host/constructor binding changed")
        index = getattr(candle, "index", None)
        if (not _index(index) or index != host.state.current_candle_index or
                index <= self._last_bar_index):
            raise SharedResolverError("shared resolver requires a new prepared engine bar")
        if host.state.current_state not in STRUCTURAL_STATES:
            raise SharedResolverError("confirmation and positions belong to engine services")
        self._last_bar_index = index
        self._last_observation = None
        step = self.constructor.step(candle, action)
        self._last_observation = (index, candle.timestamp, step)
        return step

    def observe(self, *, timestamp: Any) -> dict:
        """Detached completed-step evidence; never prepares or resolves a bar.

        Engine indices and corpus indices are distinct. Both engine index and
        bar label must identify this completion, otherwise no old step is emitted.
        """
        host = self._host
        if host.decider != "engine" or self.constructor._host is not host:
            raise SharedResolverError("shared resolver host/constructor binding changed")
        result = {"status": "NO_CURRENT_STEP", "engine_bar_index": host.state.current_candle_index,
                  "step": None,
                  "handover_id": getattr(host.state.construction_handover, "handover_id", None)}
        completed = self._last_observation
        if completed is None or completed[0] != host.state.current_candle_index:
            return result
        if completed[1] != timestamp:
            return dict(result, status="BAR_MISMATCH")
        if completed[2] is not self.constructor.last_step:
            return result
        return dict(result, status="CURRENT_STEP", step=asdict(completed[2]))
