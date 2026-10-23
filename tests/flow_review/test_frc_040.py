"""FRC-040: prompt generation requires the merged reflection dataframe."""
import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-040", raises=AssertionError)
def test_generate_prompt_passes_dataframe(tmp_path, monkeypatch, production_sandbox):
    import pandas as pd
    from agent.modes.governance_mode import _reflection_generate_prompt
    from governance.reflection_buffer_advanced import ReflectionBuffer

    # Isolate the preceding FRC-039 signature defect, leaving the real prompt API.
    dataframe = pd.DataFrame({"decision": [], "pnl_rr_net": []})
    monkeypatch.setattr(ReflectionBuffer, "load_and_merge", lambda self, **kw: dataframe)
    (tmp_path / "logs").mkdir()
    result = _reflection_generate_prompt()
    assert result.get("status") != "error", result
