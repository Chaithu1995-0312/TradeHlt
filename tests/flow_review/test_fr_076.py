"""FR-076: failed git inspection is unknown, not affirmative dirtiness."""
import subprocess

import pytest

from runtime.crt_baseline_trace import git_meta


@pytest.mark.parametrize("failure", ["missing_git", "git_error"])
@pytest.mark.xfail(strict=True, reason="FR-076")
def test_git_failure_does_not_claim_dirty(tmp_path, monkeypatch, failure):
    def fail(args, **kwargs):
        if failure == "missing_git":
            raise FileNotFoundError("git unavailable")
        raise subprocess.CalledProcessError(128, args)

    monkeypatch.setattr(subprocess, "run", fail)
    result = git_meta(tmp_path)
    assert result["repository_commit"] == "UNKNOWN"
    assert result["dirty_worktree_detail_lines"] == 0
    assert result["dirty_worktree_status"] != "DIRTY", result
