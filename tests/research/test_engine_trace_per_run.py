"""engine_trace writes the layer trace under the run folder, never the shared file (owner ruling Q1(b),
2026-11-21). Synthetic bars only; the shared results/layer_trace file is checked untouched."""
from __future__ import annotations

from pathlib import Path

import pytest

from research.study import synthetic_bars

REPO = Path(__file__).resolve().parents[2]
SHARED = REPO / "results" / "layer_trace" / "XAUUSD_layer_trace.jsonl"


@pytest.mark.slow
def test_trace_is_per_run_and_shared_file_untouched(tmp_path):
    from research.bar_pipeline.engine_trace import run_engine_trace

    frame = synthetic_bars(seed=3, bars=400, start="2026-01-05").frame.copy()
    frame["timestamp"] = frame["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    csv = tmp_path / "XAUUSD_M15.csv"
    frame.to_csv(csv, index=False)
    before = (SHARED.stat().st_size, SHARED.stat().st_mtime_ns) if SHARED.exists() else None

    out = run_engine_trace(csv, instrument="XAUUSD", version=None, out_dir=tmp_path / "run")

    path = Path(out["layer_trace_path"])
    assert path.is_file() and path.parent == (tmp_path / "run" / "layer_trace").resolve()
    first = path.read_text(encoding="utf-8").splitlines()[0]
    assert out["lt_id"] in first
    after = (SHARED.stat().st_size, SHARED.stat().st_mtime_ns) if SHARED.exists() else None
    assert before == after
