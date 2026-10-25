"""FRC-157: a manifest must not escape the per-run trace directory."""
import json
import pytest
from _t040_support import sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-157", raises=AssertionError)
def test_manifest_jsonl_cannot_escape_run(sandbox):
    from src.control_plane.run_trace_api import bars
    root = sandbox / "trace"
    run = root / "run1"
    run.mkdir(parents=True)
    write_jsonl(root / "outside.jsonl", [{"private_marker": "synthetic"}])
    (run / "manifest.json").write_text(json.dumps({"jsonl": "../outside.jsonl", "status": "running"}), encoding="utf-8")
    # _run_dir's query path guard and the module's PER-RUN read contract.
    try:
        result = bars("run1", root=root, cursor="byte")
    except (KeyError, ValueError, PermissionError):
        return
    assert not result["rows"], result
