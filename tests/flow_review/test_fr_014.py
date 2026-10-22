"""FR-014 (FIXED on this branch): the real BacktestRunner reaches StrategyOrchestrator.compute.

On BASE (75ef95ed) recent_transition_path(engine.state) was called without its required `n`; the
TypeError was swallowed and the orchestrator consensus never ran, so a real replay around the
2024-12-31 16:00 trade (candle_idx 14533) captured ZERO compute calls. With backtest.transition_path_window
read from config and passed as n, the same real replay -- run WITHOUT the probe-only n=16 isolation stub
(--no-fr014-stub) -- must capture at least one call carrying a real `_transition_path` list and must not
print the swallowed 'missing a required argument' error. Slow (a real bar-by-bar replay, ~4 min).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.slow
def test_real_replay_reaches_orchestrator_without_isolation(tmp_path, fr006_temp_patch):
    output = tmp_path / "replay"
    # fr006_temp_patch (autouse fixture) staged a copy of this working tree's backtest_v2.py, no patch applied.
    command = [sys.executable, "-B", str(Path(__file__).with_name("replay_probe.py")),
               "--output", str(output), "--source", str(fr006_temp_patch),
               "--start", "13400", "--limit", "1400", "--no-fr014-stub"]
    child = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=420,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
    if "REPLAY_PREFLIGHT_BLOCKED:" in child.stderr or "ModelResolveError" in child.stderr:
        pytest.skip("BLOCKED: governed replay dependency missing in this checkout\n" + child.stderr[-600:])
    assert child.returncode == 0, child.stdout[-800:] + child.stderr[-1500:]
    assert "missing a required argument" not in child.stderr + child.stdout
    payload = json.loads((output / "captured.json").read_text(encoding="utf-8"))
    assert payload["fr014_isolation"]["test_only"] is False
    assert payload["calls"], "orchestrator still never called (swallowed exception?)\n" + child.stderr[-1500:]
    path = payload["calls"][0]["features"].get("_transition_path")
    assert isinstance(path, list), type(path)
