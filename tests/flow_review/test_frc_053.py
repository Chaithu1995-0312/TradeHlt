"""FRC-053: a missing prerequisite must not yield full-plan success (dormant)."""

from pathlib import Path
import shutil
import pytest


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    return tmp_path

from types import SimpleNamespace
from unittest.mock import Mock


@pytest.mark.xfail(strict=True, reason="FRC-053", raises=AssertionError)
def test_unknown_step_does_not_report_plan_success(sandbox, monkeypatch):
    from agent.agent_core import AgentCore
    from agent.plan_compiler import PLAN_REGISTRY, ToolStep
    from agent.state import AgentState
    from agent.executor import Executor
    from agent.tool_registry import REGISTRY, ToolSpec

    monkeypatch.setitem(PLAN_REGISTRY, "frc053_probe",
                        [ToolStep("frc053.missing"), ToolStep("frc053.later")])
    monkeypatch.delitem(REGISTRY, "frc053.missing", raising=False)
    later = Mock(return_value={"status": "ok"})
    monkeypatch.setitem(REGISTRY, "frc053.later",
                        ToolSpec("frc053.later", "probe", {}, later))
    core = AgentCore.__new__(AgentCore)
    core.state = AgentState()
    core.audit = Mock()
    core._session_dir = str(sandbox / "sessions")
    core._max_iters = 10
    core.intent_router = SimpleNamespace(classify=lambda *a: {
        "intent_key": "frc053_probe", "mode": "pipeline"})
    core.arg_filler = SimpleNamespace(fill=lambda **kw: {"args": {}})
    core.executor = Executor(core.state, core.audit)
    core.turn("execute probe")
    later.assert_called_once()
    assert [c.tool for c in core.state.tool_calls] == ["frc053.later"]
    outcome = core.audit.write_session_summary.call_args.kwargs["outcome"]
    assert outcome != "success", "missing plan step was skipped but outcome is success"

