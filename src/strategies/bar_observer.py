"""strategies.bar_observer — ONE strategy observation per closed bar (SB-03, 2026-10-27).

Strategy state (S4 previous spread, S6 MACD buffer, S14 armed setup, S15 percentile history) advances
every time ``StrategyOrchestrator.compute`` runs. This observer is the single place that decides
*whether* it runs for a bar: the first request for a bar key computes, a repeat returns the cached
result (or re-raises the cached failure) and never computes again.

Scope of the guarantee (deliberately narrow): STRATEGY computation only. It says nothing about the
caller's other per-bar state — in the live hook the FeatureStore frame is built before the
orchestrator, so a duplicate request still reaches FeatureStore first. It also cannot supply a bar
that was never delivered; a skipped bar is a gap the strategies detect themselves (contiguity).

Pure bookkeeping: no config, no strategy logic, no I/O.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Callable, Hashable, Tuple


class StrategyBarObserver:
    """Idempotent per-(instrument, timeframe, bar timestamp) wrapper over an orchestrator."""

    def __init__(self, orchestrator, *, instrument: str, timeframe: str, keep: int = 4) -> None:
        if keep < 1:
            raise ValueError("StrategyBarObserver.keep must be >= 1 (the last bar must stay cached)")
        self._orch = orchestrator
        self._instrument = str(instrument)
        self._timeframe = str(timeframe)
        self._keep = int(keep)
        self._cache: "OrderedDict[Tuple[str, str, Hashable], object]" = OrderedDict()
        self._last = None
        #: bars whose strategies were actually computed / repeat requests answered from the cache
        self.advances = 0
        self.duplicates = 0

    @property
    def orchestrator(self):
        return self._orch

    def observe(self, timestamp: Hashable, build: Callable[[], Tuple[dict, dict]]):
        """The orchestrator result for the bar at ``timestamp``.

        ``build()`` returns ``(features, candle)`` and is only called when the bar has not been
        observed yet. A bar older than the last observed one raises (state must not move backwards).
        """
        key = (self._instrument, self._timeframe, timestamp)
        if key in self._cache:
            self.duplicates += 1
            hit = self._cache[key]
            if isinstance(hit, BaseException):
                raise hit
            return hit
        if self._last is not None and timestamp < self._last:
            raise ValueError(
                f"StrategyBarObserver: bar {timestamp!r} is older than the last observed bar "
                f"{self._last!r} for {self._instrument} {self._timeframe}")
        self._last = timestamp
        try:
            features, candle = build()
            result = self._orch.compute(features, candle)
        except Exception as exc:                      # cached so a repeat cannot advance state twice
            self._remember(key, exc)
            self.advances += 1
            raise
        self._remember(key, result)
        self.advances += 1
        return result

    def _remember(self, key, value) -> None:
        self._cache[key] = value
        while len(self._cache) > self._keep:
            self._cache.popitem(last=False)
