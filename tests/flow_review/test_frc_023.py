"""FRC-023: a step limit is not successful completion of an unfinished recipe."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-023", raises=AssertionError)
def test_step_budget_does_not_complete_unfinished_recipe():
    from agent.goal import AgentGoal
    from agent.goal_loop import GoalLoop

    loop = GoalLoop(dispatch=lambda *a: {"status": "ok"}, dispatch_denied=lambda *a: None,
                    fill_args=lambda t, s, a: {"args": a}, get_tool_schema=lambda t: {})
    goal = AgentGoal("probe", "ops_diagnose", "diagnose", max_steps=1)
    assert len(loop._seed_steps(goal)) > 1
    result = loop.run(goal)
    assert len(result.observations) == 1
    assert not result.success_met, result
