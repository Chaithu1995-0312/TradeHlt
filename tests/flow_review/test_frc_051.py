"""FRC-051: soft PASS/OK signals must not come from unrelated words."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-051", raises=AssertionError)
@pytest.mark.parametrize("output", ["TOKEN", "BROKEN", "BYPASS"])
def test_unrelated_word_is_not_pass_signal(output, monkeypatch):
    from agent.modes import truth_mode

    monkeypatch.setattr(truth_mode, "_run", lambda *a, **k: {
        "status": "fail", "passed": False, "returncode": 1,
        "stdout_tail": output, "stderr_tail": "",
    })
    result = truth_mode._construction_check()
    assert result["passed"] is False
    assert result["signals"]["mentions_pass"] is False, result["signals"]
