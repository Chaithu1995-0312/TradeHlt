"""FRC-042: the governance tool must target the active production version."""
from pathlib import Path

import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-042", raises=AssertionError)
def test_governance_tool_targets_active_version(production_sandbox, monkeypatch):
    from agent.modes.governance_mode import _governance_run_loop
    from governance.orchestrator import GovernanceOrchestrator

    # Keep real constructor wiring; stop before reflection/inference/promotion.
    monkeypatch.setattr(GovernanceOrchestrator, "run",
                        lambda self, **kw: {"target": str(self.shadow_gate.active_config_path)})
    result = _governance_run_loop()
    active = Path("configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    assert Path(result["target"]).stem == active, result
