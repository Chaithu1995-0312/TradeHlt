"""FR-106: first latch is not a witnessed UTC day rollover."""
import pytest
from test_fr_103 import sandbox


def test_first_call_preserves_supplied_same_day_counters(tmp_path, monkeypatch):
    hook = sandbox(tmp_path, monkeypatch)
    state = {"trades_today": 7, "daily_loss_pct": 2.5}
    hook._DailyResetTracker().apply_reset_if_new_day(state)
    assert state == {"trades_today": 7, "daily_loss_pct": 2.5}, "first latch erased same-day counters"


def test_only_witnessed_rollover_resets_daily_counters(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    hook = sandbox(tmp_path, monkeypatch)
    class Clock:
        value = datetime(2026, 10, 26, 23, 59, tzinfo=timezone.utc)

        @classmethod
        def now(cls, tz):
            assert tz is timezone.utc
            return cls.value

    monkeypatch.setattr(hook, "datetime", Clock)
    tracker = hook._DailyResetTracker()
    state = {"trades_today": 7, "daily_loss_pct": 2.5,
             "account_balance": 10000.0, "open_positions": 2,
             "total_open_risk_pct": 1.0, "positions": {"one": "open"}}
    original = dict(state)
    assert tracker.apply_reset_if_new_day(state) is False
    assert tracker.apply_reset_if_new_day(state) is False
    assert state == original
    Clock.value = datetime(2026, 10, 27, 0, 0, tzinfo=timezone.utc)
    assert tracker.apply_reset_if_new_day(state) is True
    assert state == {**original, "trades_today": 0, "daily_loss_pct": 0.0}
    state.update(trades_today=1, daily_loss_pct=0.4)
    assert tracker.apply_reset_if_new_day(state) is False
    assert (state["trades_today"], state["daily_loss_pct"]) == (1, 0.4)


@pytest.mark.parametrize("missing", ["trades_today", "daily_loss_pct"])
def test_missing_counters_raise_without_latching_or_mutating(tmp_path, monkeypatch, missing):
    hook = sandbox(tmp_path, monkeypatch)
    tracker = hook._DailyResetTracker()
    for witnessed in (False, True):
        if witnessed:
            tracker.apply_reset_if_new_day({"trades_today": 1, "daily_loss_pct": 0.2})
        state = {"trades_today": 7, "daily_loss_pct": 2.5}
        del state[missing]
        original = dict(state)
        previous_date = tracker._last_reset_date
        with pytest.raises(KeyError, match=missing):
            tracker.apply_reset_if_new_day(state)
        assert state == original
        assert tracker._last_reset_date == previous_date
