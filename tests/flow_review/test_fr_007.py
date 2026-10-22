"""FR-007: a session-rejected bar must still be the previous MACD observation."""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-007")
def test_cross_uses_adjacent_bar_after_session_rejection(scalper, candle, scalp_features):
    first = dict(scalp_features, hour_of_day=19.75, macd_hist_z=-1.0, momentum_score=-0.9)
    skipped = dict(scalp_features, hour_of_day=6.75, macd_hist_z=1.0)
    current = dict(scalp_features, hour_of_day=7.0, macd_hist_z=1.0)
    for f, ts in ((first, "2026-04-01 19:45:00"), (skipped, "2026-04-02 06:45:00")):
        result = scalper.compute(f, dict(candle, timestamp=ts))
    assert result.signal == "NO_TRADE", "middle bar must be session-rejected"
    # Two adjacent stream bars around the session opening: rejected 06:45 then 07:00.
    # The old accepted observation can be from yesterday; the middle bar must supersede it.
    result = scalper.compute(current, dict(candle, timestamp="2026-04-02 07:00:00"))
    assert result.signal == "BUY", result
    cfg = scalper._cfg_s6
    expected = cfg["base_confidence"] + cfg["body_step"] + cfg["volume_step"]
    assert result.confidence == pytest.approx(expected), (
        f"non-adjacent cross bonus: buffer={list(scalper._macd_buf)}, "
        f"confidence={result.confidence}, adjacent confidence={expected}")
