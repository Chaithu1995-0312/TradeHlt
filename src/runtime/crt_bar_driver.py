"""CRT bar driver: the ONE place that advances CRT engine state for a bar.

`BacktestRunner.run` and the live rail's shadow engine both drive a `CRTEngine` one closed
candle at a time. Everything that changes ENGINE STATE on that path lives here, in the
backtest's order; the caller keeps its own journal, telemetry and observation code around it.

Per bar, a caller does:

    phase = driver.advance(candle)          # HTF clock, parent feed, HTF-position fields,
                                            # warmup skip, first-HTF-close initialisation
    if phase != READY: continue
    driver.gap_reset(candle, before_reset=close_my_book)   # [G4]; callback runs before reset
    driver.apply_spread(candle)
    result = driver.process(candle, bar_features)

Nothing after `process_candle` in the backtest writes engine state (the post-commit vetoes
only write the journal), so this is the whole state path. `HTFBuilder` and `GapDetector`
moved here from `runtime/backtest_v2.py`, which re-exports them unchanged.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Callable, Optional

from config_layer.crt_engine_v2 import Candle, CRTEngine, CRTConfig
from config_layer.strict_config import tunables as _tunables

# Config-first (2026-10-21): numbers live in the top-level `backtest_telemetry` section.
_BTT = _tunables("backtest_telemetry", ("default_pip_size", ), consumer="runtime")


#: Bar phases returned by `CRTBarDriver.advance`.
WARMUP = "WARMUP"   # inside backtest.warmup_candles: nothing reaches the engine
INIT = "INIT"       # past warmup, engine not initialised yet (or initialised on this bar)
READY = "READY"     # the engine processes this bar


# ─────────────────────────────────────────────────────────────────
# HTF BUILDER — count-based RESET CLOCK only.
# The M15 CRT sweep envelope is config_layer.m15_structural_range.M15StructuralLiquidityRange
# (historical name: Range). Calendar-true parent candles are
# features.parent_candle.ParentCandleBuilder. Three objects; do not conflate.
# ─────────────────────────────────────────────────────────────────

class HTFBuilder:
    def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,
                 clock_basis: str = "count", calendar_rule: Optional[str] = None,
                 calendar=None):
        # G2 (2026-09-10): config-gated clock basis, default "count" (byte-identical to
        # pre-G2 behaviour — a pure bar counter, `current_htf_id` flips every Nth pushed
        # candle regardless of what timeframe that count is meant to represent). "calendar"
        # derives the id from `features.calendar_periods.period_key` instead — PIT-clean
        # (a pure function of the current bar's own timestamp; no lookahead) and immune to
        # the count clock's measured phase drift (a trading day's bar count need not be a
        # multiple of `candles_per_htf` — XAUUSD M15 is 92 bars/day, and 92 mod 16 = 12, so
        # the count clock never re-tiles the day and rollovers drift across all 24 hours).
        # Only `current_htf_id`/`completed_window`/`seed_candles()` change meaning under
        # "calendar" — every existing "count" consumer is untouched.
        if clock_basis not in ("count", "calendar"):
            raise ValueError(
                f"HTFBuilder: unknown clock_basis {clock_basis!r} (expected 'count' or 'calendar')"
            )
        if clock_basis == "calendar" and not calendar_rule:
            raise ValueError("HTFBuilder: clock_basis='calendar' requires calendar_rule")
        self.candles_per_htf = candles_per_htf
        self.instrument      = instrument
        self._clock_basis    = clock_basis
        self._calendar_rule  = calendar_rule
        # CH-corpus-clock-contract-v1: candles are canonical UTC; the calendar (market day
        # start) defines the period keys. The key stays in the calendar WALL frame, so the
        # HTFCAL ids are unchanged from the broker-time era.
        self._calendar       = calendar
        self._cal_key        = None   # calendar basis only; mirrors ParentCandleBuilder._cur_key
        self._buffer:      list[Candle] = []
        self._htf_idx:     int  = 0
        self._complete:    list[Candle] = []
        self._complete_id: str  = "HTF-INIT"

    @property
    def current_htf_id(self) -> str:
        return self._complete_id

    @property
    def completed_window(self) -> list[Candle]:
        return self._complete[:]

    def push(self, candle: Candle) -> bool:
        if self._clock_basis == "calendar":
            # Mirrors features.parent_candle.ParentCandleBuilder.push() exactly: the first
            # candle only seeds `_cal_key` (no spurious "closed" signal on a 1-candle
            # buffer); a period boundary closes the PRIOR buffer and starts a fresh one
            # with the boundary-crossing candle.
            from features.calendar_periods import period_key
            key = period_key(candle.timestamp, self._calendar_rule, self._calendar)
            if self._cal_key is None:
                self._cal_key = key
                self._buffer  = [candle]
                return False
            if key != self._cal_key:
                self._htf_idx    += 1
                self._complete    = self._buffer[:]
                if isinstance(self._cal_key, tuple):          # W1/MN1 keys are (year, week|month): label by period start
                    from features.calendar_periods import bucket_start
                    label = bucket_start(self._cal_key, self._calendar_rule).isoformat()
                else:                                         # hour-grid rules: the key IS the bucket start
                    label = self._cal_key.isoformat()
                self._complete_id = f"{self.instrument}-HTFCAL-{label}"
                self._cal_key     = key
                self._buffer      = [candle]
                return True
            self._buffer.append(candle)
            return False

        # count basis (unchanged, byte-identical to pre-G2 behaviour)
        self._buffer.append(candle)
        if len(self._buffer) >= self.candles_per_htf:
            self._htf_idx    += 1
            self._complete    = self._buffer[:]
            self._complete_id = f"{self.instrument}-HTF-{self._htf_idx:06d}"
            self._buffer      = []
            return True
        return False

    def seed_candles(self) -> list[Candle]:
        return self._complete[:]

    # ── CH-htfcrt-parent-candle-smc-v1 (2026-08-15): additive, zero-risk ───────────
    # `push()`'s bool, `current_htf_id`'s format, and `seed_candles()`'s contents are all
    # UNCHANGED above this line — every existing consumer (backtest_v2 itself + 3
    # research mirrors in src/research/zone_mapping/) stays bit-identical. These two
    # properties merely expose the OHLC of the count-based window HTFBuilder already
    # holds in `_complete` (previously only H/L were derived from it, by
    # RangeDetector.detect_htf_range, with O/C silently discarded).
    #
    # NOTE (important distinction): this is the count-based, stream-offset-dependent
    # window's own OHLC — cheap telemetry, not a calendar-true parent candle. It carries
    # only ONE completed window (whatever `_complete` holds at the moment of the call),
    # never a multi-period history, because HTFBuilder itself never retained more than
    # one. A genuine ≥3-period retention for the 3-candle CRT construct is a SEPARATE,
    # calendar-based object: `features.parent_candle.ParentCandleBuilder(rule, keep=3)`.
    @property
    def parent_candle(self) -> Candle | None:
        """OHLC aggregate of the current `_complete` window, or None before the first
        close. Real open/high/low/close/volume — unlike `current_htf_id` (an opaque id
        string) or `seed_candles()` (the raw child list), this is an actual candle."""
        if not self._complete:
            return None
        from features.parent_candle import _aggregate
        return _aggregate(self._complete, self._complete[0].timestamp, self._htf_idx - 1)

    @property
    def parent_history(self) -> list[Candle]:
        """The single most recently closed window as a one-item list (oldest-first
        convention, matching `ParentCandleBuilder.parent_history`), or `[]` before the
        first close. Named/shaped identically to `ParentCandleBuilder.parent_history` for
        call-site symmetry — it is NOT a multi-period ring; see the note above."""
        pc = self.parent_candle
        return [pc] if pc is not None else []


# ─────────────────────────────────────────────────────────────────
# [G4] SESSION GAP DETECTOR
# ─────────────────────────────────────────────────────────────────

class GapDetector:
    """
    Detects time gaps between consecutive candles (weekends, holidays).
    Issues a force-reset signal when gap exceeds threshold.
    Prevents stale states from leaking across sessions.
    """

    def __init__(self, gap_minutes: int, enabled: bool = True):
        self.gap_minutes = gap_minutes
        self.enabled     = enabled
        self._last_ts:   Optional[datetime] = None
        self.log = logging.getLogger("CRT.GapDetector")

    def check(self, candle: Candle) -> tuple[bool, str]:
        """Returns (gap_detected, reason_string)."""
        if not self.enabled:
            return False, ""

        if self._last_ts is None:
            self._last_ts = candle.timestamp
            return False, ""

        gap = candle.timestamp - self._last_ts
        gap_mins = gap.total_seconds() / 60

        self._last_ts = candle.timestamp

        if gap_mins > self.gap_minutes:
            reason = (
                f"Session gap detected: {gap_mins:.0f}min > {self.gap_minutes}min "
                f"({self._last_ts.strftime('%Y-%m-%d %H:%M')} → "
                f"{candle.timestamp.strftime('%Y-%m-%d %H:%M')})"
            )
            self.log.info(f"GAP RESET | {reason}")
            return True, reason

        return False, ""


# ─────────────────────────────────────────────────────────────────
# CRT-ENGINE SESSION LABEL
# ─────────────────────────────────────────────────────────────────

class SessionLabeler:
    """The CRT engine's session LABEL for a timestamp (a window name, or "OFF_SESSION").

    Distinct from the canonical feature `session` (FM-052, an int code). `broker_static`
    reads `crt_engine.session_windows`; `exchange_local` [K23 F2] reads
    `backtest.exchange_session_windows` (parsed once, not per candle).
    """

    def __init__(self, session_window_basis: str,
                 exchange_session_windows: Optional[dict], session_windows: dict):
        self._basis = session_window_basis
        self._exchange_session_windows = exchange_session_windows
        self._session_windows = session_windows
        self._exchange_windows_parsed = None

    def __call__(self, ts: datetime) -> str:
        if self._basis == "exchange_local":   # [K23 F2]
            from features.broker_clock import (
                exchange_sessions_at, parse_exchange_session_windows)
            if self._exchange_windows_parsed is None:
                self._exchange_windows_parsed = parse_exchange_session_windows(
                    self._exchange_session_windows)   # parsed once, not per candle
            hits = exchange_sessions_at(ts, self._exchange_windows_parsed)
            return hits[0] if hits else "OFF_SESSION"
        t = ts.time()
        for name, (start, end) in self._session_windows.items():
            if start <= t <= end:
                return name
        return "OFF_SESSION"


# ─────────────────────────────────────────────────────────────────
# THE DRIVER
# ─────────────────────────────────────────────────────────────────

class CRTBarDriver:
    """Advances one `CRTEngine` bar by bar, in the backtest's order.

    Owns the HTF reset clock, the ParentCRT feed, the gap detector, the warmup and
    first-HTF-close initialisation, the per-bar HTF-position state fields, the spread and
    the `process_candle` call. Holds no journal, no telemetry sink and no trade book.
    """

    def __init__(self, engine: CRTEngine, *, htf: HTFBuilder, parent_feed,
                 gap_reset_minutes: int, gap_reset_enabled: bool,
                 warmup_candles: int, htf_candles_per_range: int, bar_minutes: int,
                 simulated_spread_pct: float, session_fn: Callable[[datetime], str],
                 log: Optional[logging.Logger] = None):
        self.engine = engine
        self.htf = htf
        self.parent_feed = parent_feed
        # Constructed here (not injected) so the terminal-reason scanner
        # (semantics.registry.reset_reason_literals) resolves the gap reset's reason literal.
        self.gap_detector = GapDetector(gap_reset_minutes, gap_reset_enabled)
        self._warmup_candles = int(warmup_candles)
        self._htf_candles_per_range = int(htf_candles_per_range)
        self._bar_minutes = int(bar_minutes)
        self._spread_pct = float(simulated_spread_pct)
        self._session_fn = session_fn
        self._log = log or logging.getLogger("CRT.BarDriver")
        self.candle_idx = 0
        self.warmup_done = False
        self.initialised = False
        # [Phase 0b] HTF window position tracking (1-based within candles_per_range window)
        self.htf_pos = 0
        self.htf_remaining = self._htf_candles_per_range
        self._prev_htf_id = ""
        #: ParentCRTFeed.push()'s return on the last advanced bar (observation only).
        self.parent_closed: Any = None

    @classmethod
    def build(cls, bt_cfg, crt_cfg: CRTConfig, calendar, *, sweep_tracer=None,
              log: Optional[logging.Logger] = None) -> "CRTBarDriver":
        """Engine + clocks from a `BacktestConfig` and its `CRTConfig`, as the backtest builds them."""
        from features.calendar_periods import BAR_MINUTES
        from runtime.parent_crt_feed import ParentCRTFeed

        engine = cls.build_engine(bt_cfg, crt_cfg, sweep_tracer=sweep_tracer)
        # F-075 caller: calendar-true parent CRT. None when parent_crt.enabled is false.
        # Built BEFORE `htf` because [G2] "calendar" clock basis reuses `parent_feed.rule`.
        parent_feed = ParentCRTFeed.from_prod_config(calendar)
        if bt_cfg.reset_range_from_closed_parent and bt_cfg.htf_clock_basis != "calendar":
            raise ValueError(
                "backtest.reset_range_from_closed_parent requires htf_clock_basis='calendar' "
                "(a count window is not a chart candle)."
            )
        if bt_cfg.htf_clock_basis == "calendar" and parent_feed is None:
            raise ValueError(
                "BacktestConfig.htf_clock_basis='calendar' requires parent_crt.enabled=true "
                "(no timeframe to derive the calendar clock from)."
            )
        htf = HTFBuilder(
            bt_cfg.htf_candles_per_range, bt_cfg.instrument,
            clock_basis=bt_cfg.htf_clock_basis,
            calendar_rule=parent_feed.rule if parent_feed is not None else None,
            calendar=calendar,
        )
        return cls(
            engine, htf=htf, parent_feed=parent_feed,
            gap_reset_minutes=bt_cfg.gap_reset_minutes, gap_reset_enabled=bt_cfg.gap_reset_enabled,
            warmup_candles=bt_cfg.warmup_candles,
            htf_candles_per_range=bt_cfg.htf_candles_per_range,
            bar_minutes=BAR_MINUTES[bt_cfg.timeframe],   # CH-timeframe-ssot-v1
            simulated_spread_pct=bt_cfg.simulated_spread_pct,
            session_fn=SessionLabeler(bt_cfg.session_window_basis,
                                      bt_cfg.exchange_session_windows,
                                      crt_cfg.session_windows),
            log=log,
        )

    @staticmethod
    def _reviewed_execution(bt_cfg):
        if bt_cfg.entry_semantics != "reviewed_next_quote":
            return None
        from config_layer.reviewed_lifecycle import ReviewedExecution
        from config_layer.production_config import get_prod_section
        return ReviewedExecution(get_prod_section("setup")["reviewed_execution"])

    @staticmethod
    def build_engine(bt_cfg, crt_cfg: CRTConfig, *, sweep_tracer=None) -> CRTEngine:
        """The `CRTEngine` a `BacktestConfig` declares (every behaviour key passed explicitly)."""
        engine = CRTEngine(
            crt_cfg, sweep_tracer=sweep_tracer,
            htf_reset_exempt_sweep=bt_cfg.htf_reset_exempt_sweep,   # [K23 F4]
            htf_reset_exempt_displacement=bt_cfg.htf_reset_exempt_displacement,
            sl_anchor=bt_cfg.sl_anchor,                             # [K23 F3]
            exchange_session_windows=(                              # [K23 F2]
                bt_cfg.exchange_session_windows
                if bt_cfg.session_window_basis == "exchange_local" else None),
            target_policy=bt_cfg.target_policy,                     # [STORY-83.11]
            trade_ttl_candles=bt_cfg.trade_ttl_candles,             # [STORY-83.11]
            decider=bt_cfg.decider,                                 # [STORY-83.11]
            entry_semantics=bt_cfg.entry_semantics,                 # [entry-chain 2026-10-01]
            retest_stop_guard=bt_cfg.retest_stop_guard,             # [entry-chain 2026-10-01]
            tp1_partial=bt_cfg.tp1_partial,                         # execution_planner partial
            reviewed_execution=CRTBarDriver._reviewed_execution(bt_cfg),   # SEM-042 (None unless reviewed_next_quote)
        )
        engine.configure_construction_route(bt_cfg.construction_route)
        engine.executor.entry_origin_margin_min = bt_cfg.entry_origin_margin_min   # S-2, optional
        engine._sweep_close_through_reset = bt_cfg.sweep_close_through_reset   # optional, 2026-12-21
        engine._reset_range_from_parent = bt_cfg.reset_range_from_closed_parent   # optional, 2026-12-25
        return engine

    def advance(self, candle: Candle) -> str:
        """Clock the bar in. Returns WARMUP, INIT or READY; only READY bars reach the engine."""
        engine = self.engine
        engine._assert_construction_route()
        self.candle_idx += 1
        self.htf.push(candle)
        self.parent_closed = None
        if self.parent_feed is not None:
            self.parent_closed = self.parent_feed.push(candle)
        # [Phase 0b] Update HTF window position counter
        if self.htf.current_htf_id != self._prev_htf_id:
            self.htf_pos       = 1
            self._prev_htf_id  = self.htf.current_htf_id
            self.htf_remaining = self._htf_candles_per_range - 1
        else:
            self.htf_pos      += 1
            self.htf_remaining = max(0, self.htf_remaining - 1)
        engine.state.htf_remaining_candles = self.htf_remaining
        engine.state.htf_window_candles = self._htf_candles_per_range   # CH-timeframe-ssot-v2
        engine.state.bar_minutes = self._bar_minutes   # CH-timeframe-ssot-v1: declared bar size
        engine.telemetry.bar_minutes = self._bar_minutes

        # ── Warmup ─────────────────────────────────────────────
        if not self.warmup_done:
            if self.candle_idx < self._warmup_candles:
                return WARMUP
            self.warmup_done = True

        # ── Initialise ─────────────────────────────────────────
        if not self.initialised:
            if self.htf.seed_candles():
                # `session_label` is the CRT-engine session LABEL, not the canonical feature
                # `session` (FM-052, int8). Distinct quantity, distinct type.
                session_label = self._session_fn(candle.timestamp)
                engine.initialise_range(self.htf.seed_candles(), self.htf.current_htf_id, session_label)
                self.initialised = True
                self._log.info(f"  Engine init @ candle {self.candle_idx} | HTF={self.htf.current_htf_id}")
            return INIT
        return READY

    def gap_reset(self, candle: Candle,
                  before_reset: Optional[Callable[[str], None]] = None) -> bool:
        """[G4] Gap detection and the engine reset it forces. Returns True when it fired.

        `before_reset(reason)` runs between detection and the reset: the backtest closes its
        own journal trade there (it needs the engine's active trade, which the reset clears).
        """
        fired, reason = self.gap_detector.check(candle)
        if fired:
            if before_reset is not None:
                before_reset(reason)
            engine = self.engine
            _rev = engine.reviewed_execution
            if _rev is not None and _rev.pending is not None:
                # SEM-042: a data gap cancels an unfilled order before any quote can fill it.
                candle.index = engine.state.current_candle_index + 1
                _rev.cancel(engine, candle, reason, "CANCELLED")
            # This runs before process_candle stamps candle.index with the engine counter
            # (crt_engine_v2 process_candle), so the candle still carries the loader position.
            # Stamp the index process_candle will give it, so the reset's telemetry and event
            # use the same index basis as every other engine record. The gap reason carries no
            # "HTF", so no shadow is created here and nothing decision-side reads this index.
            candle.index = engine.state.current_candle_index + 1
            if _rev is not None and _rev.setup is not None:
                _rev.cancel(engine, candle, reason, "GAP_RESET")
            else:
                engine.sm.reset_to_range(engine.state, reason, candle, engine.ev_log)
        return fired

    def apply_spread(self, candle: Candle) -> None:
        if self._spread_pct > 0:
            self.engine.set_spread(
                candle.close * (1 - self._spread_pct / 2),
                candle.close * (1 + self._spread_pct / 2),
            )

    def process(self, candle: Candle, bar_features: Optional[dict]) -> dict:
        """`CRTEngine.process_candle` with this bar's HTF id and parent context."""
        parent_feed = self.parent_feed
        parent_state = parent_feed.bias if parent_feed is not None else None
        parent_objective = parent_feed.objective.status if parent_feed is not None else None
        if self.engine._reset_range_from_parent:   # backtest.reset_range_from_closed_parent
            self.engine._closed_parent_window = self.htf.completed_window
        return self.engine.process_candle(
            candle, self.htf.current_htf_id,
            parent_state=parent_state,
            parent_objective=parent_objective,
            bar_features=bar_features,   # [EPIC-84 A3b]
        )

    def step(self, candle: Candle, bar_features: Optional[dict]) -> Optional[dict]:
        """One whole bar for a caller with no book of its own (the live shadow).

        The backtest interleaves its journal between these calls; a caller without a journal
        runs them back to back. Returns `process_candle`'s result, or None on WARMUP/INIT bars.
        """
        if self.advance(candle) != READY:
            return None
        self.gap_reset(candle)
        self.apply_spread(candle)
        return self.process(candle, bar_features)


# ─────────────────────────────────────────────────────────────────
# LIVE SHADOW
# ─────────────────────────────────────────────────────────────────

class CRTShadowEngine:
    """A backtest-identical CRT engine run beside the live rail (live_sl_anchor=crt_engine_stop).

    It exists so the live hook can place its stop with the SAME authority the backtest uses:
    `ExecutionEngine.stop_price(state)` (displacement candle or sweep wick, per
    `backtest.sl_anchor`, plus `crt_engine.sl_atr_buffer` x the engine's price ATR). The engine
    is driven bar by bar through `CRTBarDriver`, the object `BacktestRunner.run` uses.

    The engine also manages its own simulated trades exactly as in a backtest; those are never
    sent anywhere. Its state depends on where its bar stream began (the count HTF clock and
    every range are path-dependent), as a backtest's does on its corpus start.
    """

    def __init__(self, driver: CRTBarDriver):
        self.driver = driver

    @classmethod
    def from_prod_config(cls, instrument: str) -> "CRTShadowEngine":
        """Built from the active production config the way the backtest CLI builds its engine."""
        from config_layer.production_config import PROD_VERSION, load_prod_config_from_registry
        from features.market_calendar import calendar_for_instrument
        from runtime.backtest_v2 import BacktestConfig, MultiInstrumentRunner

        crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
        bt_cfg = BacktestConfig.from_prod_config(
            instrument=instrument,
            pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, _BTT["default_pip_size"]),
            crt_config=crt_cfg,
            scorer_mode="static",          # journal-side scorer only; never reaches the engine
            allow_router_crt_config=False,
            strategy_id="",
        )
        return cls(CRTBarDriver.build(bt_cfg, crt_cfg, calendar_for_instrument(instrument),
                                      log=logging.getLogger("CRT.LiveShadow")))

    def on_bar(self, candle: Candle, bar_features: Optional[dict]) -> Optional[dict]:
        return self.driver.step(candle, bar_features)

    def stop_for(self, direction: int) -> tuple[Optional[float], str]:
        """The stop `build_trade` would place NOW for a trade in `direction` (+1 / -1).

        Returns (stop, "") or (None, reason). Never substitutes another anchor.
        """
        from config_layer.crt_engine_v2 import Direction

        engine = self.driver.engine
        state = engine.state
        if not self.driver.initialised:
            return None, "crt_shadow_not_initialised"
        if state.displacement_candle is None:
            return None, "no_displacement_candle"
        want = Direction.LONG if direction == 1 else Direction.SHORT if direction == -1 else None
        if want is None:
            return None, "invalid_direction"
        if state.direction != want:
            return None, f"direction_mismatch:engine={state.direction.name}"
        stop = engine.executor.stop_price(state)
        if stop is None:
            return None, "stop_unavailable"
        return float(stop), ""
