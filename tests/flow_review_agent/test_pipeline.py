"""EPIC-86 harness pipeline: builders, ingestion, TEST/IMPLEMENT end to end with a fake Codex, quota behaviour."""
import datetime as dt
import json
import pathlib
import subprocess
import types

import pytest

DONE_TEST = {"status": "DONE", "blocked_reason": "", "files": [], "tests": []}
DONE_IMPL = {"status": "DONE", "blocked_reason": "", "summary": "fix", "changed_files": [], "tests_run": []}
XFAIL_FAIL = ("import pytest\n\n@pytest.mark.xfail(strict=True, reason='{id}', raises=AssertionError)\n"
              "def test_bug():\n    assert 1 == 2\n")
PASSING = "def test_ok():\n    assert True\n"


def jl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def sh(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


def bug(id, sev="Med", verdict="CONFIRMED", file="src/mod.py:1", **kw):
    return {"id": id, "flow": "A-0001", "file": file, "claim": f"claim for {id} that is long enough",
            "grok_severity": sev, "severity": sev, "verdict": verdict, "codex_test": None, "fix_status": None, **kw}


PACKET = "\n====== PACKET A-0001 ======\nbody\n====== PACKET A-0002 ======\nbody\n"


@pytest.fixture
def pctx(H, ctx, tmp_path):
    repo = ctx.repo
    fr = repo / "flow_review"
    jl(fr / "ledger.jsonl", [{"flow": "A-0001", "tier": "A", "status": "PACKET_ISSUED"},
                             {"flow": "A-0002", "tier": "A", "status": "PACKET_ISSUED"},
                             {"flow": "A-0003", "tier": "A", "status": "CROSSCHECKED"}])
    for name in ("ledger_B", "ledger_C", "ledger_D"):
        jl(fr / f"{name}.jsonl", [])
    jl(fr / "bugs.jsonl", [bug("FR-001", "High"), bug("FR-002", "Low"), bug("FR-003", "Med", "FALSE ALARM")])
    for name in ("bugs_B", "bugs_C", "bugs_D"):
        jl(fr / f"{name}.jsonl", [])
    (fr / "packets").mkdir()
    (fr / "packets" / "A_batch01.md").write_text(PACKET, encoding="utf-8")
    (fr / "packets" / "A_batch02.md").write_text("\n====== PACKET A-0003 ======\nx\n", encoding="utf-8")
    sh(repo, "add", "-A")
    sh(repo, "commit", "-q", "-m", "flow_review data")
    branch = subprocess.run(["git", "-C", str(repo), "branch", "--show-current"], capture_output=True, text=True,
                            check=True).stdout.strip()
    subprocess.run(["git", "clone", "-q", str(repo), str(ctx.clone)], check=True, capture_output=True)
    ctx.cfg["clone_ref"] = f"origin/{branch}"
    ctx.cfg["deny_globs"] = [g for g in ctx.cfg["deny_globs"] if g != "data/**"]
    return ctx


def codex(payload, files=None, *, returncode=0, stderr=""):
    """Fake `codex exec`: writes `files` into the -C directory and the JSON payload into the -o file."""
    calls = []

    def runner(argv, input=None, **kw):
        calls.append(argv)
        workdir = pathlib.Path(argv[argv.index("-C") + 1])
        for rel, text in (files or {}).items():
            p = workdir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        if payload is not None:
            pathlib.Path(argv[argv.index("-o") + 1]).write_text(json.dumps(payload), encoding="utf-8")
        return types.SimpleNamespace(returncode=returncode, stdout="", stderr=stderr)

    runner.calls = calls
    return runner


def finding(file="src/mod.py", line=1, claim="the function returns the wrong value for an empty input", sev="High"):
    return {"flow": "A-0001", "file": file, "line": line, "contract_violated": "spec says X", "claim": claim,
            "breaking_input": "f([])", "severity": sev, "confidence": 80}


# ── REVIEW ───────────────────────────────────────────────────────────────────

def test_queue_review_skips_finished_packets_and_is_idempotent(P, pctx):
    first = P.queue_review(pctx)
    assert [t["source"]["ref"] for t in first] == ["A_batch01.md"]       # batch02 is already CROSSCHECKED
    assert P.queue_review(pctx) == []


def test_packet_flows_parses_banners(P, pctx):
    assert P.packet_flows(pctx.repo / "flow_review/packets/A_batch01.md") == ["A-0001", "A-0002"]


def test_review_ingests_unsure_rows_dedupes_and_advances_ledger(H, P, pctx):
    t = P.queue_review(pctx)[0]
    res = {"status": "DONE", "blocked_reason": "", "flows_reviewed": ["A-0001"],
           "findings": [finding(), finding(sev="Low", line=9, claim="another distinct defect description here")]}
    out = P.execute(pctx, t, codex(res))
    assert out["outcome"] == "OK" and len(out["added"]) == 2
    rows = H.read_jsonl(pctx.repo / "flow_review/bugs.jsonl")
    new = [r for r in rows if str(r.get("origin", "")).startswith("codex-review")]
    assert [r["id"] for r in new] == ["FR-004", "FR-005"] and all(r["verdict"] == "UNSURE" for r in new)
    status = P.flow_status(pctx)
    assert status["A-0001"] == "GROK_DONE" and status["A-0002"] == "PACKET_ISSUED" and status["A-0003"] == "CROSSCHECKED"
    # same findings again (new task would be a new dedupe key; ingest directly) add nothing
    again = P.ingest_review(pctx, t, res)
    assert again["added"] == [] and again["duplicates"] == 2


def test_ledger_never_moves_backwards(P, pctx):
    assert P.advance_ledger(pctx, ["A-0003"], "GROK_DONE") == 0
    assert P.flow_status(pctx)["A-0003"] == "CROSSCHECKED"


def test_blocked_review_records_blocked_and_adds_nothing(H, P, pctx):
    t = P.queue_review(pctx)[0]
    out = P.execute(pctx, t, codex({"status": "BLOCKED", "blocked_reason": "cannot open packet", "flows_reviewed": [],
                                     "findings": []}))
    assert out["outcome"] == "BLOCKED" and H.task_state(pctx, t["id"]) == "blocked"
    assert len(H.read_jsonl(pctx.repo / "flow_review/bugs.jsonl")) == 3


# ── TEST builders ────────────────────────────────────────────────────────────

def test_queue_tests_only_open_medium_plus_untested_and_is_idempotent(P, pctx):
    made = P.queue_tests(pctx)
    assert len(made) == 1 and made[0]["bug_ids"] == ["FR-001"]            # FR-002 Low, FR-003 false alarm skipped
    assert made[0]["allowed_paths"] == ["tests/flow_review/test_fr_001.py"]
    assert P.queue_tests(pctx) == []


def test_test_path_naming(P):
    assert P.test_path("FR-053") == "tests/flow_review/test_fr_053.py"
    assert P.test_path("FRB-9") == "tests/flow_review/test_frb_009.py"
    assert P.test_path("FR-006b") == "tests/flow_review/test_fr_006b.py"


def test_failed_test_task_rows_are_requeueable_but_inflight_are_not(H, P, pctx, mk):
    t = P.queue_tests(pctx)[0]
    assert P.untested_rows(pctx) == []                                    # in flight
    H.run_codex(pctx, t, runner=mk(None, returncode=1, stderr="usage limit"))
    assert [r["id"] for r in P.untested_rows(pctx)] == ["FR-001"]         # failed task releases its rows


# ── TEST end to end ──────────────────────────────────────────────────────────

def test_test_task_imports_failing_test_and_marks_confirmed(H, P, pctx):
    t = P.queue_tests(pctx)[0]
    rel = "tests/flow_review/test_fr_001.py"
    out = P.execute(pctx, t, codex(DONE_TEST, {rel: XFAIL_FAIL.format(id="FR-001")}))
    assert out["applied"] == ["FR-001"], out
    row = next(r for r in H.read_jsonl(pctx.repo / "flow_review/bugs.jsonl") if r["id"] == "FR-001")
    assert row["codex_test"] == rel and row["verdict"] == "CONFIRMED" and "commit" in row["codex_result"]
    assert (pctx.repo / rel).exists() and H.task_state(pctx, t["id"]) == "complete"


def test_passing_test_marks_false_alarm_and_main_tree_is_untouched(H, P, pctx):
    t = P.queue_tests(pctx)[0]
    rel = "tests/flow_review/test_fr_001.py"
    out = P.execute(pctx, t, codex(DONE_TEST, {rel: PASSING}))
    assert out["false_alarm"] == ["FR-001"]
    assert not (pctx.repo / rel).exists()
    row = next(r for r in H.read_jsonl(pctx.repo / "flow_review/bugs.jsonl") if r["id"] == "FR-001")
    assert row["verdict"].startswith("FALSE ALARM") and not row["codex_test"]


def test_codex_writing_outside_allowed_paths_is_rejected(H, P, pctx):
    t = P.queue_tests(pctx)[0]
    out = P.execute(pctx, t, codex(DONE_TEST, {"src/mod.py": "def f():\n    return 666\n",
                                                "tests/flow_review/test_fr_001.py": XFAIL_FAIL.format(id="FR-001")}))
    assert out["applied"] == ["FR-001"]                                   # the allowed file is applied alone
    assert (pctx.repo / "src/mod.py").read_text(encoding="utf-8").strip().endswith("return 1")   # src untouched


def test_codex_touching_env_or_secret_is_rejected(H, P, pctx):
    t = P.queue_tests(pctx)[0]
    leak = XFAIL_FAIL.format(id="FR-001") + "KEY = 'gsk_" + "b" * 30 + "'\n"
    out = P.execute(pctx, t, codex(DONE_TEST, {"tests/flow_review/test_fr_001.py": leak}))
    assert "FR-001" in out["rejected"] and any("secret" in r for r in out["rejected"]["FR-001"])
    assert not (pctx.repo / "tests/flow_review/test_fr_001.py").exists()


def test_missing_file_is_reported_not_applied(H, P, pctx):
    t = P.queue_tests(pctx)[0]
    out = P.execute(pctx, t, codex(DONE_TEST, {}))
    assert out["missing"] == ["FR-001"] and out["applied"] == []


# ── IMPLEMENT (approvals) ────────────────────────────────────────────────────

def seed_confirmed_test(H, P, pctx):
    """FR-001 has a committed strict-xfail test proving mod.f() should return 2."""
    rel = "tests/flow_review/test_fr_001.py"
    (pctx.repo / rel).write_text(
        "import sys, pathlib, pytest\nsys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'src'))\n"
        "import mod\n\n@pytest.mark.xfail(strict=True, reason='FR-001', raises=AssertionError)\n"
        "def test_f():\n    assert mod.f() == 2\n", encoding="utf-8")
    H.update_bug(pctx, "FR-001", codex_test=rel)
    sh(pctx.repo, "add", "-A")
    sh(pctx.repo, "commit", "-q", "-m", "confirmed test")
    return rel


FIXED_TEST = ("import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'src'))\n"
              "import mod\n\ndef test_f():\n    assert mod.f() == 2\n")


def test_no_approval_means_no_implement_task(H, P, pctx):
    assert P.queue_implement(pctx) == []


def test_approval_must_be_from_the_user_with_their_words(H, P, pctx):
    with pytest.raises(H.HarnessError):
        P.record_approval(pctx, "FR-001", "   ", ["src/mod.py"], ["t"], [])
    rec = P.record_approval(pctx, "FR-001", "yes fix FR-001", ["src/mod.py", "tests/flow_review/test_fr_001.py"],
                            ["tests/flow_review/test_fr_001.py"], ["tests/flow_review/test_keep.py"])
    assert rec["approved_by"] == "user"
    with pytest.raises(H.HarnessError):
        P.record_approval(pctx, "FR-001", "again", [], [], [])            # no double approval
    rows = H.read_jsonl(pctx.approvals)
    rows[0]["approved_by"] = "claude"
    H.write_jsonl(pctx.approvals, rows)
    with pytest.raises(H.HarnessError):
        P.queue_implement(pctx)                                          # a forged approver is rejected


def test_implement_applies_gated_fix_and_marks_fixed(H, P, pctx):
    rel = seed_confirmed_test(H, P, pctx)
    P.record_approval(pctx, "FR-001", "approved: fix FR-001", ["src/mod.py", rel], [rel],
                      ["tests/flow_review/test_keep.py"])
    t = P.queue_implement(pctx)[0]
    out = P.execute(pctx, t, codex(DONE_IMPL, {"src/mod.py": "def f():\n    return 2\n", rel: FIXED_TEST}))
    assert out.get("applied") == ["FR-001"], out
    assert (pctx.repo / "src/mod.py").read_text(encoding="utf-8").strip().endswith("return 2")
    row = next(r for r in H.read_jsonl(pctx.repo / "flow_review/bugs.jsonl") if r["id"] == "FR-001")
    assert row["fix_status"].startswith("FIXED by harness")
    assert P.queue_implement(pctx) == []                                  # fixed rows are not re-queued


def test_processing_resumes_from_stored_patches_after_clone_reset(H, P, pctx, monkeypatch):
    rel = seed_confirmed_test(H, P, pctx)
    P.record_approval(pctx, "FR-001", "approved: fix FR-001", ["src/mod.py", rel], [rel], [])
    t = P.queue_implement(pctx)[0]
    real = H.apply_and_verify
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise H.HarnessError("simulated apply crash")
        return real(*a, **k)

    monkeypatch.setattr(H, "apply_and_verify", flaky)
    runner = codex(DONE_IMPL, {"src/mod.py": "def f():\n    return 2\n", rel: FIXED_TEST})
    first = P.execute(pctx, t, runner)
    assert first["outcome"] == "REJECTED" and (pctx.results / f"{t['id']}.patches.json").exists()
    assert H.task_state(pctx, t["id"]) == "rejected"
    # a rejected task is terminal: a crash while processing does not silently re-run Codex
    assert len(runner.calls) == 1


def test_result_without_stored_patches_is_refused_not_guessed(H, P, pctx):
    rel = seed_confirmed_test(H, P, pctx)
    P.record_approval(pctx, "FR-001", "approved: fix FR-001", ["src/mod.py", rel], [rel], [])
    t = P.queue_implement(pctx)[0]
    H.write_new(pctx.results / f"{t['id']}.json", json.dumps(DONE_IMPL))      # a result with no .patches.json
    out = P.execute(pctx, t, codex(DONE_IMPL, {"src/mod.py": "def f():\n    return 2\n"}))
    assert out["outcome"] == "REJECTED" and "requeue" in out["rejected"][0]
    assert (pctx.repo / "src/mod.py").read_text(encoding="utf-8").strip().endswith("return 1")


def test_requeue_creates_new_attempt_only_for_rejected_or_blocked(H, P, pctx):
    rel = seed_confirmed_test(H, P, pctx)
    P.record_approval(pctx, "FR-001", "approved: fix FR-001", ["src/mod.py", rel], [rel], [])
    t = P.queue_implement(pctx)[0]
    with pytest.raises(H.HarnessError):
        P.requeue(pctx, t["id"])                                            # still queued
    H.append_event(pctx, "rejected", t["id"], reasons=["x"])
    again = P.requeue(pctx, t["id"])
    assert again["id"] != t["id"] and again["bug_ids"] == ["FR-001"] and again["dedupe_key"].endswith(":retry2")
    assert P.requeue(pctx, t["id"])["id"] != again["id"]                    # attempts count up
    assert P.queue_implement(pctx) == []                                    # approvals do not duplicate tasks


def test_implement_outside_scope_is_rejected_and_tree_untouched(H, P, pctx):
    rel = seed_confirmed_test(H, P, pctx)
    P.record_approval(pctx, "FR-001", "approved: fix FR-001", ["src/mod.py", rel], [rel], [])
    t = P.queue_implement(pctx)[0]
    out = P.execute(pctx, t, codex(DONE_IMPL, {"src/mod.py": "def f():\n    return 2\n", rel: FIXED_TEST,
                                                "src/other.py": "x = 1\n"}))
    assert "rejected" in out and any("outside allowed_paths" in r for r in out["rejected"])
    assert (pctx.repo / "src/mod.py").read_text(encoding="utf-8").strip().endswith("return 1")
    assert not (pctx.repo / "src/other.py").exists()


def test_implement_that_does_not_fix_the_test_is_reversed(H, P, pctx):
    rel = seed_confirmed_test(H, P, pctx)
    P.record_approval(pctx, "FR-001", "approved: fix FR-001", ["src/mod.py", rel], [rel], [])
    t = P.queue_implement(pctx)[0]
    out = P.execute(pctx, t, codex(DONE_IMPL, {"src/mod.py": "def f():\n    return 3\n", rel: FIXED_TEST}))
    assert "rejected" in out and "target test still fails" in out["rejected"][0]
    assert (pctx.repo / "src/mod.py").read_text(encoding="utf-8").strip().endswith("return 1")


# ── runner: quota, loop, claim ───────────────────────────────────────────────

def test_quota_stops_run_without_loop_and_keeps_tasks_queued(H, P, pctx):
    pctx.now = lambda: dt.datetime(2026, 10, 26, 10, 0)
    t = P.queue_review(pctx)[0]
    logs = []
    done = P.run_pending(pctx, {"REVIEW"}, runner=codex(None, returncode=1, stderr="usage limit, try again at 2:45 PM"),
                         log=logs.append)
    assert done[0]["outcome"] == "QUOTA" and any("2026-10-26 14:45" in l for l in logs)
    assert not (pctx.results / f"{t['id']}.json").exists() and P.runnable(pctx, {"REVIEW"})


def test_loop_sleeps_until_reset_then_continues(H, P, pctx):
    pctx.now = lambda: dt.datetime(2026, 10, 26, 10, 0)
    slept = []
    pctx.sleep = slept.append
    t = P.queue_review(pctx)[0]
    seq = [codex(None, returncode=1, stderr="usage limit try again at 2:45 PM"),
           codex({"status": "DONE", "blocked_reason": "", "flows_reviewed": ["A-0001"], "findings": []})]

    def runner(*a, **k):
        return (seq[0] if len(seq) > 1 else seq[0])(*a, **k)

    def stepping(*a, **k):
        r = seq[0](*a, **k)
        if len(seq) > 1:
            seq.pop(0)
        return r

    done = P.run_pending(pctx, {"REVIEW"}, runner=stepping, loop=True, log=lambda s: None)
    assert slept and slept[0] == pytest.approx(4.75 * 3600)               # slept to the reset, not a spin
    assert any(r["outcome"] == "OK" for r in done) and (pctx.results / f"{t['id']}.json").exists()


def test_tasks_claimed_by_claude_are_not_run_by_codex(H, P, pctx):
    t = P.queue_review(pctx)[0]
    H.claim(pctx, t["id"], "claude")
    assert P.runnable(pctx, {"REVIEW"}) == []


def test_status_counts_and_verify(H, P, pctx):
    import importlib.util, sys
    spec = importlib.util.spec_from_file_location("epic86_cli", H.HERE / "cli.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    t = P.queue_review(pctx)[0]
    P.execute(pctx, t, codex({"status": "DONE", "blocked_reason": "", "flows_reviewed": ["A-0001"],
                              "findings": [finding()]}))
    st = cli.status(pctx)
    assert st["tasks"] == 1 and st["results"] == 1 and st["chain_problems"] == []
    assert st["by_type_state"] == {"REVIEW:complete": 1}
    assert cli.verify(pctx) == []
