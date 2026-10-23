"""FRC-013: an explicit no-promotion instruction must remain effective."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-013", raises=AssertionError)
def test_negated_promote_respects_explicit_false():
    from agent.goal import AgentGoal
    from agent.goal_loop import GoalLoop

    goal = AgentGoal("probe", "campaign_pipeline", "tune EURUSD; do not promote",
                     context={"include_promote": False})
    loop = GoalLoop(dispatch=lambda *a: None, dispatch_denied=lambda *a: None,
                    fill_args=lambda *a: {}, get_tool_schema=lambda *a: {})
    assert "promotion.promote_from_checkpoint" not in [s.tool for s in loop._seed_steps(goal)]
