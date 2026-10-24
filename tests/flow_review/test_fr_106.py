"""FR-106: first latch is not a witnessed UTC day rollover."""
import pytest
from test_fr_103 import sandbox


@pytest.mark.xfail(strict=True, reason="FR-106")
def test_first_call_preserves_supplied_same_day_counters(tmp_path, monkeypatch):
    hook = sandbox(tmp_path, monkeypatch)
    state = {"trades_today": 7, "daily_loss_pct": 2.5}
    hook._DailyResetTracker().apply_reset_if_new_day(state)
    assert state == {"trades_today": 7, "daily_loss_pct": 2.5}, "first latch erased same-day counters"
