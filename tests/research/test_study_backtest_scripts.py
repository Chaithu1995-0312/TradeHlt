"""W4 BacktestRunner scripts on the study envelope (Wave 2): entry-point contract, no backtest run.

Each script must (a) declare a W4 StudySpec, (b) reach the envelope from the command line, and
(c) refuse a synthetic source outside tests. The real BacktestRunner path is covered by
test_study_backtest.py (adapter, fake script) and by recorded real 3-month runs."""
from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

from research.study.config import REPO_ROOT

pytestmark = pytest.mark.slow   # 38 subprocess starts, ~130 s (docs/reference/test-class-timings.json)

# script, study id
SCRIPTS = [
    ("scripts/analysis/session_sweep.py", "session_sweep"),
    ("scripts/analysis/detection_sweep.py", "detection_sweep"),
    ("scripts/analysis/consensus_sweep.py", "consensus_sweep"),
    ("scripts/research/execution_planner_replay.py", "execution_planner_replay"),
    ("scripts/analysis/f048_decision_probe.py", "f048_decision_probe"),
    ("scripts/analysis/phase1_shadow_memory_subsystem_probe.py", "shadow_memory_subsystem_probe"),
    ("scripts/analysis/shadow_cross_range_restoration_probe.py", "shadow_cross_range_restoration_probe"),
    ("scripts/analysis/soft_conf_ema_double_update_probe.py", "soft_conf_ema_double_update_probe"),
    ("scripts/research/crt_occupancy_feeder_smoke.py", "crt_occupancy_feeder_smoke"),
    ("scripts/analysis/phase1_resolver_replay_evidence.py", "phase1_resolver_replay_evidence"),
    ("scripts/analysis/equation_validation.py", "equation_validation"),
    ("scripts/analysis/crt_xauusd_runtime_trace.py", "crt_xauusd_runtime_trace"),
    ("scripts/analysis/p1_sweep_memory_diag.py", "p1_sweep_memory_diag"),
    ("scripts/analysis/p2_disp_exemption_diag.py", "p2_disp_exemption_diag"),
    ("scripts/analysis/p3a_zone_attribution_diag.py", "p3a_zone_attribution_diag"),
    ("scripts/analysis/p3b_session_relax_diag.py", "p3b_session_relax_diag"),
    ("scripts/analysis/p3c_zone_relax_diag.py", "p3c_zone_relax_diag"),
    ("scripts/analysis/p3c1_build_trade_audit.py", "p3c1_build_trade_audit"),
    ("scripts/analysis/p4_execution_intent_attribution.py", "p4_execution_intent_attribution"),
    # Wave 3: frame-based CRT replay scripts (the script's own logic runs on the window CSV)
    ("scripts/analysis/crt_episode_number_trace.py", "crt_episode_number_trace"),
    ("scripts/analysis/session_filter_funnel_probe.py", "session_filter_funnel_probe"),
    ("scripts/analysis/xauusd_excel_feature_state_trace.py", "xauusd_excel_feature_state_trace"),
    ("scripts/analysis/run_crt_trace_workflow.py", "run_crt_trace_workflow"),
    ("scripts/analysis/trade_intent_ownership_shadow.py", "trade_intent_ownership_shadow"),
    ("scripts/analysis/crt_fail_reason_diagnostic.py", "crt_fail_reason_diagnostic"),
    ("scripts/research/xauusd_episode_semantic_reconstruction.py", "xauusd_episode_semantic_reconstruction"),
    ("scripts/analysis/feature_math_decision_flip_probe.py", "feature_math_decision_flip_probe"),
    # Wave 3b: multi-instrument scripts, one source (one instrument) per run
    ("scripts/analysis/model_evidence_survey.py", "model_evidence_survey"),
    ("scripts/analysis/crt_guard_ablation_run.py", "crt_guard_ablation_run"),
    ("scripts/research/bitnet_shadow_diagnostic.py", "bitnet_shadow_diagnostic"),
    ("scripts/research/dimensional_mix_shadow_diagnostic.py", "dimensional_mix_shadow_diagnostic"),
    ("scripts/research/gate_measurement_m_gate_01.py", "gate_measurement_m_gate_01"),
    ("scripts/research/model_shadow_protocol.py", "model_shadow_protocol"),
]


def _study_spec_call(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "StudySpec":
            return node
    return None


@pytest.mark.parametrize("rel,study_id", SCRIPTS)
def test_declares_a_w4_study_spec(rel, study_id):
    call = _study_spec_call(REPO_ROOT / rel)
    assert call is not None, f"{rel}: no StudySpec"
    assert call.args[0].value == study_id
    assert {k.arg: k.value.value for k in call.keywords}["workflow"] == "W4"


@pytest.mark.parametrize("rel,study_id", SCRIPTS)
def test_command_line_reaches_envelope_and_refuses_synthetic(rel, study_id, tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "PYTEST_CURRENT_TEST"}
    run_dir_flag = {"f048_decision_probe.py": "--run-dir",
                    "phase1_resolver_replay_evidence.py": "--study-dir",
                    "trade_intent_ownership_shadow.py": "--run-dir",
                    "xauusd_episode_semantic_reconstruction.py": "--run-dir",
                    "model_evidence_survey.py": "--run-dir",
                    "bitnet_shadow_diagnostic.py": "--run-dir",
                    "dimensional_mix_shadow_diagnostic.py": "--run-dir",
                    "model_shadow_protocol.py": "--run-dir"}.get(Path(rel).name, "--out")
    argv = ["--source", "synthetic:seed=1,bars=10", "--run-id", "t", run_dir_flag, str(tmp_path / "run")]
    if rel.endswith("equation_validation.py"):
        argv = ["run", *argv]
    proc = subprocess.run([sys.executable, str(REPO_ROOT / rel), *argv], capture_output=True, text=True, env=env,
                          cwd=REPO_ROOT, timeout=300)
    assert proc.returncode != 0
    assert "synthetic bars are for tests" in (proc.stderr + proc.stdout), (proc.stdout + proc.stderr)[-800:]
