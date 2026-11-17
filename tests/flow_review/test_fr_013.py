"""FR-013 diagnostic only: no contract establishes that cooldown includes the trigger.

The source explicitly calls this a post-HARD-drift pause. It is inside the
TRADE_OPENED branch and therefore counts eligible trade-open attempts, not all bars.
Passing this measurement is NOT evidence of an off-by-one defect.
"""
from unittest.mock import Mock
from drift_probe import blocks, environment


def test_measure_trigger_plus_configured_post_drift_attempts():
    gate, cooldown = blocks()
    monitor = Mock()
    monitor.detect_drift_severity.side_effect = ["hard", "none"]
    env = environment(monitor)
    exec(gate, env)
    assert env["_drift_vetoed"] and env["_drift_pause_remaining"] == 3
    vetoes = [True]
    for _ in range(4):
        env["_p5_rejected"] = False
        exec(cooldown, env)
        exec(gate, env)
        vetoes.append(env["_p5_rejected"] or env["_drift_vetoed"])
    assert vetoes == [True, True, True, True, False]
    print("FR-013 observed trigger + N post-drift trade-open attempts; N-bars-total intent unestablished")
