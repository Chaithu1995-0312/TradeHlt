"""Controlled inputs for additional lane-2 tests; production functions run unchanged."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone


START = datetime(2026, 4, 1, 7, tzinfo=timezone.utc)


def review_engine(**overrides):
    from config_layer.crt_engine_v2 import CRTEngine
    from config_layer.production_config import get_active_version, load_prod_config_from_registry
    cfg = load_prod_config_from_registry(get_active_version(), "XAUUSD")
    cfg = replace(cfg, **overrides)
    return CRTEngine.from_production(cfg, intrabar_exits=True)


def bar(index, close=102.0, **kw):
    from config_layer.crt_engine_v2 import Candle
    values = dict(timestamp=START + timedelta(minutes=15 * index), open=close,
                  high=close + 1, low=close - 1, close=close, index=index)
    values.update(kw)
    return Candle(**values)


def expanding_engine():
    from config_layer.crt_engine_v2 import CRTState, Direction
    from config_layer.crt_constructor import CRTConstructor
    engine = review_engine(max_expansion_age_candles=10, max_expansion_age_hours=0.0,
                           retest_depth_max=0.35, retest_atr_depth_fraction=0.5,
                           retest_min_depth_atr_fraction=0.1)
    # Explicit native-construction test route, so retest priority is exercised.
    engine.decider = "engine"
    engine.constructor = CRTConstructor(engine, profile="engine_compatible")
    state = engine.state
    state.current_state = CRTState.EXPANSION
    state.direction = Direction.LONG
    state.atr_abs = 10.0
    state._expansion_entry_idx = 10
    state._displacement_entry_idx = 9
    state._expansion_entry_ts = bar(10).timestamp
    state.current_candle_index = 10
    engine.telemetry.on_candidate_opened("CAND-FR-LANE2", 8, bar(8).timestamp.isoformat(), shadow=False)
    engine.telemetry.on_state_entered("EXPANSION", 10, bar(10).timestamp)
    return engine
