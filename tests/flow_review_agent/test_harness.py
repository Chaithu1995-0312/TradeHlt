"""EPIC-86 Codex harness: one test per acceptance criterion (typed contract, fail closed, least privilege,
diff gate, verification by tests, auditable, idempotent)."""
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time

import pytest

from conftest import review_ok


def mk_task(H, ctx, type="REVIEW", **kw):
    args = dict(type=type, dedupe_key=f"k-{type}-{time.time_ns()}", source_kind="packet", source_ref="p.md",
                prompt="Review the packet and report findings as JSON.", allowed_paths=[], tier="A")
    args.update(kw)
    return H.create_task(ctx, **args)[0]


# ── 1 typed contract ─────────────────────────────────────────────────────────

def test_config_missing_key_raises(H, tmp_path):
    cfg = json.loads((H.HERE / "config.json").read_text(encoding="utf-8"))
    del cfg["model"]
    p = tmp_path / "c.json"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(H.HarnessError, match="model"):
        H.load_config(p)


def test_task_schema_rejects_bad_task(H, ctx):
    with pytest.raises(H.HarnessError):
        H.create_task(ctx, type="REVIEW", dedupe_key="x", source_kind="packet", source_ref="p", prompt="short",
                      allowed_paths=[], tier="A")          # prompt shorter than 20 chars
    with pytest.raises(H.HarnessError):
        H.create_task(ctx, type="REVIEW", dedupe_key="y", source_kind="packet", source_ref="p",
                      prompt="long enough prompt text here", allowed_paths=[], tier="Z")


def test_garbage_output_is_schema_fail_and_no_result(H, ctx, mk):
    t = mk_task(H, ctx)
    out = H.run_codex(ctx, t, runner=mk("not json at all"))
    assert out.kind == "SCHEMA_FAIL"
    assert not (ctx.results / f"{t['id']}.json").exists()
    assert list(ctx.results.glob(f"{t['id']}.rejected*.txt"))          # raw output kept, never a result


def test_wrong_shape_is_schema_fail(H, ctx, mk):
    t = mk_task(H, ctx)
    out = H.run_codex(ctx, t, runner=mk({"status": "DONE"}))
    assert out.kind == "SCHEMA_FAIL"


# ── 2 fail closed ────────────────────────────────────────────────────────────

def test_ok_run_writes_result_once_and_refuses_overwrite(H, ctx, mk):
    t = mk_task(H, ctx)
    out = H.run_codex(ctx, t, runner=mk(review_ok()))
    assert out.kind == "OK"
    assert json.loads((ctx.results / f"{t['id']}.json").read_text(encoding="utf-8"))["status"] == "DONE"
    with pytest.raises(H.HarnessError, match="never overwrite"):
        H.run_codex(ctx, t, runner=mk(review_ok()))


def test_quota_writes_no_result_and_parses_reset(H, ctx, mk):
    ctx.now = lambda: dt.datetime(2026, 10, 26, 10, 30)
    t = mk_task(H, ctx)
    runner = mk(None, returncode=1, stderr="ERROR: You've hit your usage limit. try again at 2:45 PM.")
    out = H.run_codex(ctx, t, runner=runner)
    assert out.kind == "QUOTA" and out.reset_at == dt.datetime(2026, 10, 26, 14, 45)
    assert not (ctx.results / f"{t['id']}.json").exists()
    assert H.task_state(ctx, t["id"]) == "failed:QUOTA"


def test_quota_reset_time_rolls_to_tomorrow(H, ctx):
    ctx.now = lambda: dt.datetime(2026, 10, 26, 16, 0)
    assert H.parse_reset(ctx, "try again at 7:44 AM") == dt.datetime(2026, 10, 27, 7, 44)


@pytest.mark.parametrize("kw,kind", [
    (dict(returncode=1, stderr="401 Unauthorized"), "AUTH"),
    (dict(returncode=2, stderr="boom"), "CRASH"),
    (dict(returncode=0, stderr="", write_out=False), "CRASH"),                      # empty output
    (dict(raises=subprocess.TimeoutExpired(cmd="codex", timeout=1)), "TIMEOUT"),
])
def test_failures_never_write_a_result(H, ctx, mk, kw, kind):
    t = mk_task(H, ctx)
    out = H.run_codex(ctx, t, runner=mk(None if kw.get("write_out") is False else None, **kw))
    assert out.kind == kind
    assert not (ctx.results / f"{t['id']}.json").exists()
    assert H.task_state(ctx, t["id"]) == f"failed:{kind}"


def test_failed_task_is_retryable_after_failure(H, ctx, mk):
    t = mk_task(H, ctx)
    H.run_codex(ctx, t, runner=mk(None, returncode=1, stderr="usage limit"))
    assert H.run_codex(ctx, t, runner=mk(review_ok())).kind == "OK"


def test_blocked_result_is_recorded_as_blocked(H, ctx, mk):
    t = mk_task(H, ctx)
    out = H.run_codex(ctx, t, runner=mk({"status": "BLOCKED", "blocked_reason": "cannot read file", "flows_reviewed": [],
                                         "findings": []}))
    assert out.kind == "BLOCKED"


# ── 3 least privilege ────────────────────────────────────────────────────────

def test_review_is_read_only_on_main_repo(H, ctx, mk):
    t = mk_task(H, ctx, type="REVIEW")
    r = mk(review_ok())
    H.run_codex(ctx, t, runner=r)
    argv = r.calls[0]["argv"]
    assert argv[argv.index("-s") + 1] == "read-only" and argv[argv.index("-C") + 1] == str(ctx.repo)
    assert "--ephemeral" in argv and "--output-schema" in argv and argv[-1] == "-"


def test_test_and_implement_run_in_clone_workspace_write(H, ctx, mk):
    for typ in ("TEST", "IMPLEMENT"):
        t = mk_task(H, ctx, type=typ, allowed_paths=["tests/flow_review/test_x.py"])
        r = mk({"status": "DONE", "blocked_reason": "", "files": [], "tests": [], "summary": "", "changed_files": [],
                "tests_run": []})
        H.run_codex(ctx, t, runner=r)
        argv = r.calls[0]["argv"]
        assert argv[argv.index("-s") + 1] == "workspace-write" and argv[argv.index("-C") + 1] == str(ctx.clone)


def test_prompt_carries_rules_and_allowed_paths(H, ctx, mk):
    t = mk_task(H, ctx, type="TEST", allowed_paths=["tests/flow_review/test_x.py"])
    r = mk({"status": "DONE", "blocked_reason": "", "files": [], "tests": []})
    H.run_codex(ctx, t, runner=r)
    sent = r.calls[0]["input"]
    assert "tests/flow_review/test_x.py" in sent and "never read or print .env" in sent and "git commit" in sent


# ── 4 diff gate ──────────────────────────────────────────────────────────────

PATCH_OK = "+++ b/x\n+def test():\n+    assert True\n"


def gate(H, ctx, names, patch=PATCH_OK, allowed=("tests/flow_review/test_*.py",), typ="TEST"):
    return H.gate_diff(ctx, {"type": typ, "allowed_paths": list(allowed)}, patch, names)


def test_gate_passes_clean_diff(H, ctx):
    assert gate(H, ctx, ["tests/flow_review/test_a.py"]) == []


@pytest.mark.parametrize("name,frag", [
    ("../outside.py", "escape"), ("/abs/path.py", "escape"), ("tests/../../x.py", "escape"),
    (".env", "denied"), ("configs/production/v1.json", "denied"), ("data/x.csv", "denied"), (".git/config", "denied"),
    ("src/mod.py", "outside allowed"),
])
def test_gate_rejects_paths(H, ctx, name, frag):
    assert any(frag in r for r in gate(H, ctx, [name]))


def test_gate_rejects_empty_diff(H, ctx):
    assert "empty diff" in gate(H, ctx, [])


def test_gate_rejects_secret_in_added_lines(H, ctx):
    bad = "+++ b/x\n+KEY = 'gsk_" + "a" * 30 + "'\n"
    assert any("secret" in r for r in gate(H, ctx, ["tests/flow_review/test_a.py"], bad))


def test_gate_ignores_secret_looking_text_in_removed_lines(H, ctx):
    ok = "--- a/x\n-KEY = 'gsk_" + "a" * 30 + "'\n+++ b/x\n+x = 1\n"
    assert gate(H, ctx, ["tests/flow_review/test_a.py"], ok) == []


def test_gate_rejects_oversize_diff(H, ctx):
    big = "+++ b/x\n" + "".join(f"+line{i}\n" for i in range(80))
    assert any("too large" in r for r in gate(H, ctx, ["tests/flow_review/test_a.py"], big))


# ── 5 verification by tests ──────────────────────────────────────────────────

def make_patch(H, ctx, files: dict[str, str]) -> tuple[str, list[str]]:
    """Build a real patch by writing files, diffing, then restoring the tree."""
    for rel, text in files.items():
        p = ctx.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    names = list(files)
    H.git(ctx, ctx.repo, "add", "-N", "--", *names)
    patch = H.git(ctx, ctx.repo, "diff", "--binary", "HEAD")
    H.git(ctx, ctx.repo, "apply", "-R", "-", input=patch)
    H.git(ctx, ctx.repo, "reset", "-q", "--", *names)          # drop the intent-to-add entries
    for rel in files:
        assert not (ctx.repo / rel).exists() or H.git(ctx, ctx.repo, "status", "--porcelain", "--", rel).strip() == ""
    return patch, names


FAIL_XFAIL = ("import pytest\n\n@pytest.mark.xfail(strict=True, reason='FR-999')\n"
              "def test_bug():\n    assert 1 == 2\n")
PASSING = "def test_ok():\n    assert True\n"


def task_for(type, names, target=None, regression=()):
    return {"id": "T-TEST-0001", "type": type, "bug_ids": ["FR-999"], "allowed_paths": names,
            "tests": {"target": target or [], "regression": list(regression)}}


def test_test_task_failing_strict_xfail_is_applied_and_committed(H, ctx):
    rel = "tests/flow_review/test_bug.py"
    patch, names = make_patch(H, ctx, {rel: FAIL_XFAIL})
    ok, info = H.apply_and_verify(ctx, task_for("TEST", names, [rel]), patch, names)
    assert ok, info
    assert (ctx.repo / rel).exists()
    log = H.git(ctx, ctx.repo, "log", "--format=%B", "-1")
    assert "[nolog]" in log and "Co-Authored-By" in log


def test_test_task_that_passes_is_reverted_as_false_alarm(H, ctx):
    rel = "tests/flow_review/test_ok.py"
    patch, names = make_patch(H, ctx, {rel: PASSING})
    head = H.git(ctx, ctx.repo, "rev-parse", "HEAD")
    ok, info = H.apply_and_verify(ctx, task_for("TEST", names, [rel]), patch, names)
    assert not ok and "false alarm" in info
    assert not (ctx.repo / rel).exists() and H.git(ctx, ctx.repo, "rev-parse", "HEAD") == head


def test_implement_green_target_and_regression_commits(H, ctx):
    # target test goes red -> green through the patch
    tgt = "tests/flow_review/test_target.py"
    h0 = tgt
    (ctx.repo / "tests/flow_review/test_target.py").write_text(
        "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'src'))\n"
        "import mod\n\ndef test_f():\n    assert mod.f() == 2\n", encoding="utf-8")
    H.git(ctx, ctx.repo, "add", "-A")
    H.git(ctx, ctx.repo, "commit", "-q", "-m", "add target")
    patch, names = make_patch(H, ctx, {"src/mod.py": "def f():\n    return 2\n"})
    task = task_for("IMPLEMENT", ["src/mod.py"], [h0], ["tests/flow_review/test_keep.py"])
    ok, info = H.apply_and_verify(ctx, task, patch, names)
    assert ok, info
    assert (ctx.repo / "src/mod.py").read_text(encoding="utf-8").strip().endswith("return 2")


def test_implement_with_red_regression_is_reversed(H, ctx):
    (ctx.repo / "tests/flow_review/test_keep.py").write_text(
        "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'src'))\n"
        "import mod\n\ndef test_keep():\n    assert mod.f() == 1\n", encoding="utf-8")
    (ctx.repo / "tests/flow_review/test_target.py").write_text("def test_t():\n    assert True\n", encoding="utf-8")
    H.git(ctx, ctx.repo, "add", "-A")
    H.git(ctx, ctx.repo, "commit", "-q", "-m", "add tests")
    before = (ctx.repo / "src/mod.py").read_text(encoding="utf-8")
    patch, names = make_patch(H, ctx, {"src/mod.py": "def f():\n    return 99\n"})
    task = task_for("IMPLEMENT", ["src/mod.py"], ["tests/flow_review/test_target.py"],
                    ["tests/flow_review/test_keep.py"])
    ok, info = H.apply_and_verify(ctx, task, patch, names)
    assert not ok and "regression" in info
    assert (ctx.repo / "src/mod.py").read_text(encoding="utf-8") == before


def test_apply_refuses_when_main_tree_is_dirty_on_those_paths(H, ctx):
    rel = "tests/flow_review/test_bug.py"
    patch, names = make_patch(H, ctx, {rel: FAIL_XFAIL})
    (ctx.repo / rel).write_text("# someone else's work\n", encoding="utf-8")
    ok, info = H.apply_and_verify(ctx, task_for("TEST", names, [rel]), patch, names)
    assert not ok and "uncommitted" in info
    assert (ctx.repo / rel).read_text(encoding="utf-8") == "# someone else's work\n"


# ── 8 auditable / 9 idempotent ───────────────────────────────────────────────

def test_events_chain_detects_edit(H, ctx):
    H.append_event(ctx, "queued", "T-REVIEW-0001")
    H.append_event(ctx, "started", "T-REVIEW-0001")
    assert H.verify_events(ctx) == []
    lines = ctx.events.read_text(encoding="utf-8").splitlines()
    ev = json.loads(lines[0])
    ev["task"] = "T-REVIEW-0099"
    lines[0] = json.dumps(ev, sort_keys=True)
    ctx.events.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert H.verify_events(ctx)


def test_create_task_is_idempotent_and_ids_unique(H, ctx):
    a, created_a = H.create_task(ctx, type="REVIEW", dedupe_key="same", source_kind="packet", source_ref="p",
                                 prompt="Review the packet and report findings.", allowed_paths=[], tier="A")
    b, created_b = H.create_task(ctx, type="REVIEW", dedupe_key="same", source_kind="packet", source_ref="p",
                                 prompt="Review the packet and report findings.", allowed_paths=[], tier="A")
    c, _ = H.create_task(ctx, type="REVIEW", dedupe_key="other", source_kind="packet", source_ref="p2",
                         prompt="Review the packet and report findings.", allowed_paths=[], tier="A")
    assert created_a and not created_b and a["id"] == b["id"] and c["id"] != a["id"]
    assert len(H.list_tasks(ctx)) == 2


def test_stale_lock_is_set_aside_and_retaken(H, ctx):
    stale = ctx.home / ".demo.lock"
    stale.write_text("999 0", encoding="utf-8")
    old = time.time() - 100
    import os
    os.utime(stale, (old, old))
    with H.lock(ctx, "demo"):
        assert stale.exists()
    assert not stale.exists() and list(ctx.home.glob(".demo.lock.stale*"))   # old lock renamed, not deleted


def test_lock_released_after_exception(H, ctx):
    with pytest.raises(RuntimeError):
        with H.lock(ctx, "boom"):
            raise RuntimeError("x")
    assert not (ctx.home / ".boom.lock").exists()


def test_claim_blocks_finished_task(H, ctx):
    t = mk_task(H, ctx)
    H.append_event(ctx, "applied", t["id"])
    with pytest.raises(H.HarnessError):
        H.claim(ctx, t["id"], "claude")


def test_write_new_never_overwrites(H, tmp_path):
    p = tmp_path / "a.txt"
    H.write_new(p, "one")
    with pytest.raises(FileExistsError):
        H.write_new(p, "two")
    assert p.read_text(encoding="utf-8") == "one"


def test_lf_patch_applies_to_crlf_working_copy(H, ctx):
    """Clone patches are LF; the main working copy may be CRLF (autocrlf). The apply must still work."""
    rel = "tests/flow_review/test_crlf.py"
    crlf = "def test_a():\r\n    assert 1 == 1\r\n\r\ndef test_b():\r\n    assert 2 == 2\r\n"
    (ctx.repo / rel).write_bytes(crlf.encode())
    H.git(ctx, ctx.repo, "config", "core.autocrlf", "false")
    H.git(ctx, ctx.repo, "add", "-A")
    H.git(ctx, ctx.repo, "commit", "-q", "-m", "crlf file")
    lf = crlf.replace("\r\n", "\n")
    patch = ("diff --git a/{r} b/{r}\n--- a/{r}\n+++ b/{r}\n@@ -1,5 +1,8 @@\n def test_a():\n     assert 1 == 1\n \n"
             " def test_b():\n     assert 2 == 2\n+\n+def test_c():\n+    assert 3 == 3\n").format(r=rel)
    task = {"id": "T-IMPLEMENT-0001", "type": "IMPLEMENT", "bug_ids": ["FR-1"], "allowed_paths": [rel],
            "tests": {"target": [rel], "regression": []}}
    ok, info = H.apply_and_verify(ctx, task, patch, [rel])
    assert ok, info
    assert "test_c" in (ctx.repo / rel).read_text(encoding="utf-8")


def test_regression_outside_flow_review_keeps_its_root_conftest(H, ctx):
    (ctx.repo / "tests" / "conftest.py").write_text(
        "import pytest\n\n@pytest.fixture\ndef marker():\n    return 7\n", encoding="utf-8")
    (ctx.repo / "tests" / "test_root.py").write_text("def test_uses_root(marker):\n    assert marker == 7\n",
                                                     encoding="utf-8")
    rc, out = H.run_pytest(ctx, ["tests/test_root.py"], runxfail=False)
    assert rc == 0, out                      # would fail with --confcutdir=tests/flow_review
