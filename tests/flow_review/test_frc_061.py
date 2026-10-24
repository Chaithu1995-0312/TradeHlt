"""FRC-061: _load_run_record promises lookup by run_id, not an eight-char cousin."""
import json
from pathlib import Path
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-061", raises=AssertionError)
def test_run_lookup_respects_full_id(sandbox, monkeypatch):
    from agent import findings_synthesizer as f
    real_path = Path
    # Replace the hardcoded legacy D: root before the loader performs any I/O.
    monkeypatch.setattr(f, "Path", lambda value: sandbox / "legacy" if value == "D:/Tradelatest" else real_path(value))
    results = sandbox / "results"
    results.mkdir()
    cousin = {"_run_record": True, "run_id": "12345678bbbb"}
    target = {"_run_record": True, "run_id": "12345678aaaa"}
    (results / "12345678_cousin.json").write_text(json.dumps(cousin))
    (results / "12345678_target.json").write_text(json.dumps(target))
    # Make candidate order deterministic, without replacing matching logic.
    glob = real_path.glob
    monkeypatch.setattr(real_path, "glob", lambda p, pattern: iter([results / "12345678_cousin.json", results / "12345678_target.json"]) if p == results else glob(p, pattern))
    assert f._load_run_record(target["run_id"]) == target
