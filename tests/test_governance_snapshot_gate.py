"""Staged-snapshot mode of the governance gate (scripts/maintenance/check_governance_invariants.py).

The pre-commit floor used to run in the shared working tree, so one session's unstaged
edit could fail every other session's commit. In snapshot mode the hook loads the STAGED
tree into a separate checkout and runs the floor there. These tests use a throwaway git
repo: a staged version and a different unstaged version of the same file, then check the
snapshot holds the staged one and the main tree is left alone.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[1] / "scripts/maintenance/check_governance_invariants.py"
_spec = importlib.util.spec_from_file_location("check_governance_invariants_snapshot", _SRC)
chk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chk)


def _git(cwd: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                          text=True, env=env).stdout.strip()


@pytest.fixture()
def repo(tmp_path: Path) -> tuple[Path, Path]:
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q")
    _git(main, "config", "core.autocrlf", "false")
    (main / "floor.txt").write_text("committed\n", encoding="utf-8")
    (main / "gone.txt").write_text("will be deleted\n", encoding="utf-8")
    _git(main, "add", "floor.txt", "gone.txt")
    _git(main, "commit", "-q", "-m", "base")
    snap = tmp_path / "snap"
    _git(main, "worktree", "add", "-q", "--detach", str(snap))
    return main, snap


def _stage_and_dirty(main: Path) -> str:
    (main / "floor.txt").write_text("staged\n", encoding="utf-8")
    _git(main, "add", "floor.txt")
    _git(main, "rm", "-q", "gone.txt")
    # another session's unfinished work, NOT staged
    (main / "floor.txt").write_text("someone else's half-done edit\n", encoding="utf-8")
    (main / "untracked.txt").write_text("other WIP\n", encoding="utf-8")
    return _git(main, "write-tree")


def test_snapshot_holds_staged_content_not_unstaged(repo: tuple[Path, Path]) -> None:
    main, snap = repo
    tree = _stage_and_dirty(main)
    chk.sync_snapshot(str(snap), tree)
    assert (snap / "floor.txt").read_text(encoding="utf-8") == "staged\n"
    assert not (snap / "gone.txt").exists()        # staged deletion is reflected
    assert not (snap / "untracked.txt").exists()   # untracked WIP never leaks in


def test_main_tree_is_left_alone(repo: tuple[Path, Path]) -> None:
    main, snap = repo
    tree = _stage_and_dirty(main)
    chk.sync_snapshot(str(snap), tree)
    assert (main / "floor.txt").read_text(encoding="utf-8") == "someone else's half-done edit\n"
    assert (main / "untracked.txt").exists()
    assert _git(main, "write-tree") == tree        # main index unchanged


def test_hook_git_env_does_not_redirect_snapshot(repo: tuple[Path, Path], monkeypatch) -> None:
    """git exports GIT_INDEX_FILE to hooks; the snapshot must still use its own index."""
    main, snap = repo
    tree = _stage_and_dirty(main)
    monkeypatch.setenv("GIT_INDEX_FILE", str(main / ".git" / "index"))
    chk.sync_snapshot(str(snap), tree, _git(main, "rev-parse", "HEAD"))
    assert (snap / "floor.txt").read_text(encoding="utf-8") == "staged\n"
    monkeypatch.delenv("GIT_INDEX_FILE")
    assert _git(main, "write-tree") == tree
    # Planted-break check (2026-11-06): without the env strip the FILE still looks right,
    # but the snapshot's own index stays stale — tests that call git there see a dirty tree.
    assert _git(snap, "write-tree") == tree
    assert _git(snap, "diff", "--name-only") == ""            # files == index


def test_snapshot_shows_the_same_staged_change_as_main(repo: tuple[Path, Path]) -> None:
    main, snap = repo
    _git(main, "commit", "-q", "--allow-empty", "-m", "main moved on")  # snapshot HEAD now stale
    tree = _stage_and_dirty(main)
    chk.sync_snapshot(str(snap), tree, _git(main, "rev-parse", "HEAD"))
    assert _git(snap, "rev-parse", "HEAD") == _git(main, "rev-parse", "HEAD")
    assert _git(snap, "diff", "--cached", "--name-status") == _git(main, "diff", "--cached", "--name-status")
    assert _git(snap, "diff", "--name-only") == ""


def test_resync_overwrites_files_a_previous_run_changed(repo: tuple[Path, Path]) -> None:
    main, snap = repo
    tree = _stage_and_dirty(main)
    (snap / "floor.txt").write_text("left over by a test run\n", encoding="utf-8")
    chk.sync_snapshot(str(snap), tree)
    assert (snap / "floor.txt").read_text(encoding="utf-8") == "staged\n"


def test_lock_is_exclusive_and_released(tmp_path: Path, monkeypatch) -> None:
    lock = chk._acquire_lock(str(tmp_path))
    monkeypatch.setattr(chk, "SNAPSHOT_LOCK_WAIT_S", 0)
    monkeypatch.setattr(chk.time, "sleep", lambda _s: None)
    with pytest.raises(TimeoutError):
        chk._acquire_lock(str(tmp_path))
    lock.unlink()
    chk._acquire_lock(str(tmp_path)).unlink()


def test_clean_git_env_strips_only_git_vars(monkeypatch) -> None:
    monkeypatch.setenv("GIT_INDEX_FILE", "x")
    monkeypatch.setenv("GIT_DIR", "y")
    monkeypatch.setenv("KEEP_ME", "1")
    env = chk._clean_git_env()
    assert "GIT_INDEX_FILE" not in env and "GIT_DIR" not in env
    assert env["KEEP_ME"] == "1"
