"""FRC-015: campaign input directories must reach the write confirmation gate."""
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-015", raises=AssertionError)
def test_campaign_seed_reaches_confirmation():
    from agent.executor import Executor, PendingConfirmation
    from agent.modes import pipeline_mode  # register the real tuner tool
    from agent.recipes.campaign_pipeline import campaign_seed_steps
    from agent.state import AgentState

    step = campaign_seed_steps(instruments="EURUSD")[0]
    assert step.tool == "tuner.run_multi"
    executor = Executor(AgentState(), SimpleNamespace(write_step=lambda **kw: None))
    result = executor.dispatch(step.tool, step.default_args)
    assert isinstance(result, PendingConfirmation), result
