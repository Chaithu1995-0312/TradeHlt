"""FRC-133: an interrupted scan must disclose incomplete evidence."""
import builtins
import pytest
from _t040_support import sandbox, dashboard, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-133", raises=AssertionError)
def test_partial_scan_discloses_read_error(dashboard, sandbox, monkeypatch):
    path = write_jsonl(sandbox / "opportunities.jsonl", [{"direction": "long", "rr_achieved": 1}])
    api = dashboard.TradingDashboardAPI()
    monkeypatch.setattr(api, "_find_opportunity_file", lambda *a: path)
    complete = api.opportunity_stats_payload()
    original = builtins.open
    attempted = []

    class Interrupted:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def __iter__(self):
            yield '{"direction":"long","rr_achieved":1}\n'
            attempted.append(True)
            raise OSError("synthetic interrupted read")

    monkeypatch.setattr(builtins, "open", lambda p, *a, **kw: Interrupted() if p == path else original(p, *a, **kw))
    partial = api.opportunity_stats_payload()
    assert attempted
    # CLAUDE.md 6.6: incomplete evidence cannot silently present as complete.
    assert partial != complete, partial
