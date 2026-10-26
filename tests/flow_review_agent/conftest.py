"""Fixtures for the EPIC-86 Codex harness tests. No network, no real Codex: runs are driven by a fake runner."""
import importlib.util
import json
import pathlib
import subprocess
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
AGENT = ROOT / "flow_review" / "agent"


def _load():
    spec = importlib.util.spec_from_file_location("epic86_harness", AGENT / "harness.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["epic86_harness"] = mod
    sys.modules["harness"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="session")
def H():
    return _load()


@pytest.fixture(scope="session")
def P(H):
    spec = importlib.util.spec_from_file_location("epic86_pipeline", AGENT / "pipeline.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["epic86_pipeline"] = mod
    spec.loader.exec_module(mod)
    return mod


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


@pytest.fixture
def ctx(H, tmp_path):
    """A Ctx over a temp 'repo' (real git repo) + temp home, with a dummy codex binary file."""
    repo = tmp_path / "repo"
    (repo / "tests" / "flow_review").mkdir(parents=True)
    (repo / "src").mkdir()
    (repo / "src" / "mod.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    (repo / "tests" / "flow_review" / "test_keep.py").write_text("def test_keep():\n    assert True\n", encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "t")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init")
    fake_bin = tmp_path / "codex_bin" / "codex.exe"
    fake_bin.parent.mkdir()
    fake_bin.write_text("fake", encoding="utf-8")
    cfg = H.load_config()
    cfg.update(repo_path=str(repo), clone_path=str(tmp_path / "clone"), python=sys.executable,
               codex_glob=str(fake_bin), stale_lock_s=1, max_diff_lines={"TEST": 50, "IMPLEMENT": 50})
    cfg["timeouts_s"] = dict(cfg["timeouts_s"], pytest=120, git=60)
    home = tmp_path / "home"
    c = H.Ctx(cfg=cfg, home=home, schemas=AGENT / "schemas")
    c.ensure()
    return c


def make_runner(payload=None, *, returncode=0, stdout="", stderr="", raises=None, write_out=True):
    """A fake subprocess.run for run_codex: writes the -o file like `codex exec -o` does."""
    calls = []

    def runner(argv, input=None, **kw):
        calls.append({"argv": argv, "input": input, "kw": kw})
        if raises:
            raise raises
        if write_out and payload is not None:
            out = pathlib.Path(argv[argv.index("-o") + 1])
            out.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
        return types.SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)

    runner.calls = calls
    return runner


@pytest.fixture
def mk():
    return make_runner


def review_ok():
    return {"status": "DONE", "blocked_reason": "", "flows_reviewed": ["A-0001"], "findings": []}
