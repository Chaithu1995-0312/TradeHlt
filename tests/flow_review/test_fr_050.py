"""FR-050: final ACCEPT alone is not evidence of a score-origin acceptance."""
import pytest
from test_fr_027 import isolate_imports


@pytest.mark.xfail(strict=True, reason="FR-050")
def test_missing_raw_decision_does_not_count_as_score_acceptance(tmp_path, monkeypatch):
    isolate_imports(monkeypatch, tmp_path)
    from runtime.unified_replay_harness import _summarize_bitnet_results

    explicit = {"decision": "EXECUTE", "bitnet_decision": "ACCEPT", "bitnet_raw_decision": "ACCEPT"}
    assert _summarize_bitnet_results([explicit])["accepted_by_score"] == 1
    missing_raw = {"decision": "EXECUTE", "bitnet_decision": "ACCEPT"}
    result = _summarize_bitnet_results([missing_raw])
    assert result["rows_total"] == 1
    assert result["accepted_by_score"] == 0, result
