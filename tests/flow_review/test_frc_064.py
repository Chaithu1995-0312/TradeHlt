"""FRC-064: synthesize_finding explicitly promises never to raise."""
from types import SimpleNamespace
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-064", raises=TypeError)
def test_numeric_anomalies_do_not_escape(sandbox, monkeypatch):
    from agent import findings_synthesizer as f, groq_client as g
    from config_layer import production_config as p
    monkeypatch.setattr(f, "_FINDINGS_LOG", str(sandbox / "findings.jsonl"))
    monkeypatch.setattr(f, "_load_run_record", lambda rid: {"run_id": rid, "status": "done"})
    monkeypatch.setattr(f, "_resolve_script_path", lambda run: None)
    monkeypatch.setattr(p, "get_prod_section", lambda section: {
        "findings": {"enabled": True, "log_tail_lines": 5, "max_source_chars": 100},
        "groq": {"model": "synthetic"}})
    monkeypatch.setattr(g, "GroqClient", lambda: SimpleNamespace(chat=lambda **kw: '{"anomalies": 7, "recommended_next": []}'))
    result = f.synthesize_finding("12345678aaaa")
    assert isinstance(result, dict)
