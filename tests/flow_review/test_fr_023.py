"""FR-023: age/TTL telemetry on an interrupted episode with an active candle TTL."""
import pytest
from additional_probe import bar, expanding_engine


@pytest.mark.xfail(strict=True, reason="FR-023")
def test_reset_preserves_age_fraction_when_expansion_ttl_is_active():
    engine = expanding_engine()
    assert engine.config.max_expansion_age_candles == 10
    engine.state.current_candle_index = 15
    engine.sm.reset_to_range(engine.state, "HTF changed: next window", bar(15), engine.ev_log)
    rows = engine.telemetry.flush()
    row = next(r for r in rows if r["kind"] == "EXPANSION_RETRACE_CHECK")
    assert row["duration_candles"] == 5 and row["ended_by"] == "reset"
    assert (row["age_pct_of_threshold"], row["freshness_ratio"]) == (50.0, 0.5), row
