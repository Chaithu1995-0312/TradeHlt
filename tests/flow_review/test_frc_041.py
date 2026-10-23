"""FRC-041: inference consumes a prompt file, whereas reflection returns text."""
import pytest
from types import SimpleNamespace
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-041", raises=AssertionError)
def test_dry_run_supplies_prompt_path(tmp_path, monkeypatch, production_sandbox):
    from agent.modes.governance_mode import _meta_governor_dry_run
    from governance.reflection_buffer_advanced import ReflectionBuffer
    from governance import bitnet_governance_executor as bitnet

    monkeypatch.setattr(ReflectionBuffer, "load_and_merge", lambda self, **kw: [])
    # Adapt around FRC-040 with the real producer, which writes a file and returns text.
    original = ReflectionBuffer.generate_prompt_payload

    def generate(self):
        self.compressed_summary = {"summary": {"n_total": 2}}
        return original(self, None)

    monkeypatch.setattr(ReflectionBuffer, "generate_prompt_payload", generate)
    (tmp_path / "logs").mkdir()
    # If path handling succeeds, no external executable is launched.
    monkeypatch.setattr(bitnet.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout='{"fusion_min_score":0.6}'))
    result = _meta_governor_dry_run()
    assert result.get("status") != "error", result
