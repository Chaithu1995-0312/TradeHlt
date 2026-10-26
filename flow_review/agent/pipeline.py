"""EPIC-86 harness pipeline: task builders (idempotent), result ingestion and the runner. Library, no argparse.

Flow:  queue_review/queue_tests/queue_implement -> run_pending -> run_codex (harness.py) -> process_result.
REVIEW findings become UNSURE rows (deduped); Medium+ rows are queued as TEST tasks; a TEST file reaches the main
tree only if it fails with --runxfail there; IMPLEMENT exists only for approvals.jsonl entries made by the user.
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as _dt
import hashlib
import json
import pathlib
import re
from typing import Callable, Optional

try:
    import harness as H  # cli.py puts flow_review/agent on sys.path; tests alias it in conftest
except ImportError:  # pragma: no cover
    import epic86_harness as H

LADDER = ["PENDING", "PACKET_ISSUED", "GROK_DONE", "CROSSCHECKED", "TESTED"]
DONE_STATES = {"CROSSCHECKED", "TESTED", "SKIPPED_TRIVIAL"}


# ── ledgers ──────────────────────────────────────────────────────────────────

def ledger_rows(ctx) -> dict[str, tuple[pathlib.Path, list[dict]]]:
    out = {}
    for tier, rel in ctx.cfg["ledger_files"].items():
        path = ctx.repo / rel
        out[tier] = (path, H.read_jsonl(path))
    return out


def flow_status(ctx) -> dict[str, str]:
    status = {}
    for tier, (_, rows) in ledger_rows(ctx).items():
        for r in rows:
            if r.get("tier", tier) == tier:
                status[r["flow"]] = r.get("status", "PENDING")
    return status


def advance_ledger(ctx, flows: list[str], to: str) -> int:
    """Move flows forward on the ladder, never backwards. Returns how many changed."""
    changed = 0
    want = {f.split("#")[0] for f in flows}
    for tier, (path, rows) in ledger_rows(ctx).items():
        hit = False
        for r in rows:
            if r["flow"] in want and r.get("tier", tier) == tier:
                cur = r.get("status", "PENDING")
                if cur in LADDER and LADDER.index(cur) < LADDER.index(to):
                    r["status"] = to
                    hit = True
                    changed += 1
        if hit:
            with H.lock(ctx, "rows"):
                H.write_jsonl(path, rows)
    return changed


def packet_flows(path: pathlib.Path) -> list[str]:
    ids = re.findall(r"^=+ PACKET ([A-D]-\d{4})(?:#\S+)? =+$", path.read_text(encoding="utf-8", errors="replace"), re.M)
    return list(dict.fromkeys(ids))


# ── REVIEW ───────────────────────────────────────────────────────────────────

REVIEW_PROMPT = (
    "You are a strict senior engineer doing a SEMANTIC review (logic and intent, not style). Open and read this "
    "packet file completely: {packet}\n"
    "It contains several flow packets (banner lines 'PACKET <flow id>'), each with a spec, code, a KNOWN list "
    "(do not re-report) and rules. Review EVERY flow in it. You may read other repo files to resolve doubts, but do "
    "not run code. Ignore the packet's Markdown table reply format: report in the JSON output schema instead. "
    "Report only defects where you can name the violated contract (file:line, what the code does, what it should do). "
    "'different' is not 'wrong'; unreachable code is not a bug; when unsure lower the confidence. If there are no "
    "findings return an empty list. flows_reviewed must list every flow id you actually reviewed."
)


def queue_review(ctx, packets_dir: Optional[pathlib.Path] = None, tier: Optional[str] = None,
                 limit: int = 10 ** 6) -> list[dict]:
    """One REVIEW task per packet file that still has a flow below CROSSCHECKED. Idempotent."""
    packets_dir = packets_dir or ctx.repo / "flow_review" / "packets"
    status = flow_status(ctx)
    created = []
    for p in sorted(packets_dir.glob("[A-D]_batch*.md")):
        if tier and not p.name.startswith(tier):
            continue
        flows = packet_flows(p)
        if not flows or all(status.get(f, "PENDING") in DONE_STATES for f in flows):
            continue
        task, new = H.create_task(ctx, type="REVIEW", dedupe_key=f"review:{p.name}", source_kind="packet",
                                  source_ref=p.name, prompt=REVIEW_PROMPT.format(packet=p.as_posix()),
                                  allowed_paths=[], tier=p.name[0])
        if new:
            created.append(task)
            if len(created) >= limit:
                break
    return created


def _norm(s: str) -> str:
    return re.sub(r"\W+", " ", s.lower()).strip()


def finding_key(file: str, line: int, claim: str) -> str:
    return hashlib.sha256(f"{file.replace(chr(92), '/')}:{line}:{_norm(claim)[:80]}".encode()).hexdigest()[:12]


def next_bug_id(rows: list[dict], prefix: str) -> int:
    nums = [int(m.group(1)) for r in rows if (m := re.fullmatch(re.escape(prefix) + r"(\d+)[a-z]?", r["id"]))]
    return max(nums, default=0) + 1


def ingest_review(ctx, task: dict, result: dict) -> dict:
    tier = task["tier"]
    prefix = ctx.cfg["tier_prefix"][tier]
    path = ctx.repo / ctx.cfg["bug_files"][prefix]
    added, dup = [], 0
    with H.lock(ctx, "rows"):
        rows = H.read_jsonl(path)
        seen = set()
        for r in rows:
            m = re.match(r"([^:]+):(\d+)", str(r.get("file", "")))
            if m:
                seen.add(finding_key(m.group(1), int(m.group(2)), str(r.get("claim", ""))))
        for f in result["findings"]:
            key = finding_key(f["file"], f["line"], f["claim"])
            if key in seen:
                dup += 1
                continue
            seen.add(key)
            n = next_bug_id(rows, prefix)
            row = {"id": f"{prefix}{n:03d}", "flow": f["flow"], "file": f"{f['file']}:{f['line']}", "claim": f["claim"],
                   "grok_severity": f["severity"], "severity": f["severity"], "verdict": "UNSURE",
                   "close_category": None, "known": None,
                   "source_check": f"harness {task['id']}: Codex REVIEW, not cross-checked. Contract: "
                                   f"{f['contract_violated']}. Breaking input: {f['breaking_input']}",
                   "codex_test": None, "origin": f"codex-review {task['id']}", "fix_status": None,
                   "confidence": f["confidence"]}
            rows.append(row)
            added.append(row["id"])
        if added:
            H.write_jsonl(path, rows)
    moved = advance_ledger(ctx, result["flows_reviewed"], "GROK_DONE")
    H.append_event(ctx, "ingested", task["id"], rows_added=added, duplicates=dup, flows_advanced=moved)
    return {"added": added, "duplicates": dup}


# ── TEST ─────────────────────────────────────────────────────────────────────

TEST_PROMPT = (
    "Write failing pytest tests that PROVE the following suspected defects exist on the CURRENT code. One test file "
    "per row at exactly the path given. Each test must import and call the real code (do not mock the behaviour "
    "under test), assert the CORRECT behaviour, and be marked @pytest.mark.xfail(strict=True, reason='<row id>', "
    "raises=AssertionError). First read the cited code and make sure the claim is true: if the test PASSES on the "
    "current code the claim is a false alarm - say so in the result, do not weaken the assertion. Use only the "
    "paths listed under ALLOWED PATHS. Check each file with: {python} -m pytest -q --confcutdir=tests/flow_review "
    "-p no:cacheprovider --runxfail <file> (expect failed) and without --runxfail (expect xfailed). Report each "
    "row in the result: bug_id, nodeid, runxfail_outcome, reason.\n\nROWS:\n{rows}"
)


def test_path(bug_id: str) -> str:
    m = re.fullmatch(r"(FR[BCD]?)-(\d+)([a-z]?)", bug_id)
    if not m:
        raise H.HarnessError(f"bad bug id {bug_id}")
    return f"tests/flow_review/test_{m.group(1).lower()}_{int(m.group(2)):03d}{m.group(3)}.py"


def rows_in_flight(ctx) -> set[str]:
    """Bug ids covered by a TEST/IMPLEMENT task that has not failed (so no duplicate work is queued)."""
    events = H.read_events(ctx)
    busy = set()
    for t in H.list_tasks(ctx):
        if t["type"] in ("TEST", "IMPLEMENT") and not H.task_state(ctx, t["id"], events).startswith("failed"):
            busy.update(t["bug_ids"])
    return busy


def untested_rows(ctx, tier: Optional[str] = None) -> list[dict]:
    busy = rows_in_flight(ctx)
    out = []
    for prefix, rel in ctx.cfg["bug_files"].items():
        if tier and ctx.cfg["tier_prefix"][tier] != prefix:
            continue
        for r in H.read_jsonl(ctx.repo / rel):
            if H.is_open_medium_plus(ctx, r) and not r.get("codex_test") and r["id"] not in busy:
                out.append(r)
    return sorted(out, key=lambda r: r["id"])


def queue_tests(ctx, tier: Optional[str] = None, chunk: int = 8, limit: int = 10 ** 6) -> list[dict]:
    created = []
    rows = untested_rows(ctx, tier)
    by_tier: dict[str, list[dict]] = {}
    for r in rows:
        by_tier.setdefault(next(t for t, p in ctx.cfg["tier_prefix"].items() if r["id"].startswith(p)), []).append(r)
    for t, group in sorted(by_tier.items()):
        for i in range(0, len(group), chunk):
            part = group[i:i + chunk]
            text = "\n".join(f"- {r['id']} [{H.severity(r)}] {r['file']}: {r['claim']} "
                             f"(source check: {str(r.get('source_check', ''))[:300]}) -> write {test_path(r['id'])}"
                             for r in part)
            task, new = H.create_task(
                ctx, type="TEST", dedupe_key="test:" + ",".join(r["id"] for r in part), source_kind="bug_row",
                source_ref=part[0]["id"], prompt=TEST_PROMPT.format(python=ctx.cfg["python"], rows=text),
                allowed_paths=[test_path(r["id"]) for r in part], tier=t, bug_ids=[r["id"] for r in part],
                target_tests=[test_path(r["id"]) for r in part])
            if new:
                created.append(task)
                if len(created) >= limit:
                    return created
    return created


# ── IMPLEMENT (only for user approvals) ──────────────────────────────────────

IMPL_PROMPT = (
    "Fix the confirmed defect below with the SMALLEST correct change. The user approved this fix. A failing test "
    "already proves it: {target}. Make that test pass by changing the source, then remove its "
    "@pytest.mark.xfail marker (the test must then pass normally). Do not touch anything outside ALLOWED PATHS, do "
    "not refactor, do not change configs. Run: {python} -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider "
    "{target} {regression}. In the result list changed_files and the tests you ran.\n\nDEFECT {bug}: {claim}\n"
    "File: {file}\nSource check: {check}"
)


def read_approvals(ctx) -> list[dict]:
    rows = H.read_jsonl(ctx.approvals)
    need = ("bug_id", "approved_by", "date", "user_message", "allowed_paths", "target_tests")
    for r in rows:
        missing = [k for k in need if k not in r]
        if missing or r["approved_by"] != "user" or not str(r["user_message"]).strip():
            raise H.HarnessError(f"invalid approval {r.get('bug_id')}: missing {missing} or approver not 'user'")
    return rows


def record_approval(ctx, bug_id: str, user_message: str, allowed_paths: list[str], target_tests: list[str],
                    regression: list[str]) -> dict:
    """Appends an approval. Run ONLY when the user approved this specific bug in chat; user_message quotes them."""
    rec = {"bug_id": bug_id, "approved_by": "user", "date": ctx.now().date().isoformat(),
           "user_message": user_message, "allowed_paths": allowed_paths, "target_tests": target_tests,
           "regression": regression}
    if not user_message.strip():
        raise H.HarnessError("approval needs the user's own words")
    with H.lock(ctx, "approvals"):
        rows = H.read_jsonl(ctx.approvals)
        if any(r["bug_id"] == bug_id for r in rows):
            raise H.HarnessError(f"{bug_id} already approved")
        rows.append(rec)
        H.write_jsonl(ctx.approvals, rows)
    return rec


def queue_implement(ctx) -> list[dict]:
    created = []
    for a in read_approvals(ctx):
        prefix = next(p for p in ctx.cfg["bug_files"] if a["bug_id"].startswith(p) and
                      re.fullmatch(r"\d+[a-z]?", a["bug_id"][len(p):]))
        row = next((r for r in H.read_jsonl(ctx.repo / ctx.cfg["bug_files"][prefix]) if r["id"] == a["bug_id"]), None)
        if row is None:
            raise H.HarnessError(f"approved bug {a['bug_id']} not found")
        if str(row.get("fix_status") or "").upper().startswith("FIXED"):
            continue
        tier = next(t for t, p in ctx.cfg["tier_prefix"].items() if p == prefix)
        text = IMPL_PROMPT.format(target=" ".join(a["target_tests"]), python=ctx.cfg["python"],
                                  regression=" ".join(a.get("regression", [])), bug=row["id"], claim=row["claim"],
                                  file=row["file"], check=str(row.get("source_check", ""))[:600])
        task, new = H.create_task(ctx, type="IMPLEMENT", dedupe_key=f"impl:{a['bug_id']}", source_kind="approval",
                                  source_ref=a["bug_id"], prompt=text, allowed_paths=a["allowed_paths"],
                                  tier=tier, bug_ids=[a["bug_id"]], target_tests=a["target_tests"],
                                  regression=a.get("regression", []))
        if new:
            created.append(task)
    return created


def requeue(ctx, task_id: str) -> dict:
    """New attempt for a task that ended rejected/blocked. The old task and its result stay as the record.
    IMPLEMENT keeps its approval: the new task is built from the same approved scope."""
    old = H.load_task(ctx, task_id)
    state = H.task_state(ctx, task_id)
    if state not in ("rejected", "blocked"):
        raise H.HarnessError(f"{task_id} is {state!r}; only rejected or blocked tasks can be requeued")
    attempt = 2 + sum(1 for t in H.list_tasks(ctx) if t["dedupe_key"].startswith(old["dedupe_key"].split(":retry")[0] + ":retry"))
    base = old["dedupe_key"].split(":retry")[0]
    if old["type"] == "IMPLEMENT" and not any(a["bug_id"] == old["bug_ids"][0] for a in read_approvals(ctx)):
        raise H.HarnessError("no approval on file for this bug")
    task, _ = H.create_task(ctx, type=old["type"], dedupe_key=f"{base}:retry{attempt}", source_kind=old["source"]["kind"],
                            source_ref=old["source"]["ref"], prompt=old["prompt"], allowed_paths=old["allowed_paths"],
                            tier=old["tier"], bug_ids=old["bug_ids"], target_tests=old["tests"]["target"],
                            regression=old["tests"]["regression"])
    return task


# ── processing results ───────────────────────────────────────────────────────

def clone_snapshot(ctx) -> tuple[set[str], dict[str, str]]:
    before = H.prepare_clone(ctx)
    return before, {p: H._file_sha(ctx.clone / p) for p in before}


def patches_by_file(ctx, before: set[str], hashes: dict[str, str]) -> dict[str, str]:
    """One patch per changed file in the clone (tracked edits and new/changed untracked files)."""
    new = [p for p in H._untracked(ctx, ctx.clone) if p not in before or H._file_sha(ctx.clone / p) != hashes.get(p)]
    if new:
        H.git(ctx, ctx.clone, "add", "-N", "--", *new)
    try:
        names = [l for l in H.git(ctx, ctx.clone, "diff", "--name-only", "HEAD").splitlines() if l]
        return {n: H.git(ctx, ctx.clone, "diff", "--binary", "HEAD", "--", n) for n in names}
    finally:
        if new:
            H.git(ctx, ctx.clone, "reset", "-q", "--", *new, check=False)


def process_test(ctx, task: dict, result: dict, patches: dict[str, str]) -> dict:
    summary = {"applied": [], "false_alarm": [], "rejected": {}, "missing": []}
    for bug in task["bug_ids"]:
        rel = test_path(bug)
        patch = patches.get(rel)
        if not patch:
            summary["missing"].append(bug)
            continue
        one = {**task, "allowed_paths": [rel], "tests": {"target": [rel], "regression": []}, "bug_ids": [bug]}
        reasons = H.gate_diff(ctx, one, patch, [rel])
        if reasons:
            summary["rejected"][bug] = reasons
            H.append_event(ctx, "rejected", task["id"], bug=bug, reasons=reasons)
            continue
        ok, info = H.apply_and_verify(ctx, one, patch, [rel])
        if ok:
            H.update_bug(ctx, bug, codex_test=rel, verdict="CONFIRMED",
                         codex_result=f"harness {task['id']}: fails with --runxfail, strict xfail normally; commit {info}")
            summary["applied"].append(bug)
            H.append_event(ctx, "applied", task["id"], bug=bug, commit=info, diff_sha=H.sha(patch))
        elif "false alarm" in info:
            H.update_bug(ctx, bug, verdict="FALSE ALARM (test passes on current code)",
                         codex_result=f"harness {task['id']}: test passes with --runxfail")
            summary["false_alarm"].append(bug)
            H.append_event(ctx, "false_alarm", task["id"], bug=bug)
        else:
            summary["rejected"][bug] = [info[:300]]
            H.append_event(ctx, "rejected", task["id"], bug=bug, reasons=[info[:300]])
    if task["bug_ids"] and all(b in summary["applied"] + summary["false_alarm"] for b in task["bug_ids"]):
        H.append_event(ctx, "complete", task["id"])
    return summary


def process_implement(ctx, task: dict, result: dict, patches: dict[str, str]) -> dict:
    bug = task["bug_ids"][0]
    patch = "".join(patches.values())
    names = list(patches)
    reasons = H.gate_diff(ctx, task, patch, names)
    if reasons:
        H.append_event(ctx, "rejected", task["id"], bug=bug, reasons=reasons)
        return {"rejected": reasons}
    ok, info = H.apply_and_verify(ctx, task, patch, names)
    if ok:
        H.update_bug(ctx, bug, fix_status=f"FIXED by harness {task['id']} commit {info} (user-approved)")
        H.append_event(ctx, "applied", task["id"], bug=bug, commit=info, diff_sha=H.sha(patch))
        return {"applied": [bug], "commit": info}
    H.append_event(ctx, "rejected", task["id"], bug=bug, reasons=[info[:300]])
    return {"rejected": [info[:300]]}


# ── runner ───────────────────────────────────────────────────────────────────

def runnable(ctx, types: set[str]) -> list[dict]:
    events = H.read_events(ctx)
    out = []
    for t in H.list_tasks(ctx):
        if t["type"] not in types or t["claimed_by"] != "codex":
            continue
        st = H.task_state(ctx, t["id"], events)
        if st in H.TERMINAL or st == "complete":
            continue
        out.append(t)
    order = {"REVIEW": 0, "TEST": 1, "IMPLEMENT": 2}
    return sorted(out, key=lambda t: (order[t["type"]], t["id"]))


def execute(ctx, task: dict, runner: Callable) -> dict:
    """Run one task end to end. Returns a dict with outcome info; never raises on a Codex failure."""
    result_path = ctx.results / f"{task['id']}.json"
    outcome_kind = "RESULT_EXISTS"
    before = hashes = None
    if task["type"] != "REVIEW":
        patches_path = ctx.results / f"{task['id']}.patches.json"
        with H.lock(ctx, "clone"):
            if patches_path.exists():            # resume: the verification input is the stored artifact, not the clone
                result = json.loads(result_path.read_text(encoding="utf-8"))
                patches = json.loads(patches_path.read_text(encoding="utf-8"))
            else:
                if result_path.exists():
                    # A result without stored patches cannot be verified: the clone is no baseline (it holds other
                    # tasks' leftovers). Refuse instead of guessing; `requeue` creates a fresh task.
                    H.append_event(ctx, "rejected", task["id"], reasons=["result has no stored patches; requeue"])
                    return {"id": task["id"], "outcome": "REJECTED", "applied": [],
                            "rejected": ["result has no stored patches; requeue"]}
                before, hashes = clone_snapshot(ctx)
                out = H.run_codex(ctx, task, runner=runner)
                outcome_kind = out.kind
                if out.kind not in ("OK", "BLOCKED"):
                    return {"id": task["id"], "outcome": out.kind, "reset_at": out.reset_at, "detail": out.detail}
                result = json.loads(result_path.read_text(encoding="utf-8"))
                if result["status"] == "BLOCKED":
                    H.append_event(ctx, "blocked", task["id"], reason=result.get("blocked_reason", ""))
                    return {"id": task["id"], "outcome": "BLOCKED", "detail": result.get("blocked_reason", "")}
                patches = patches_by_file(ctx, before, hashes)
                H.write_new(patches_path, json.dumps(patches, indent=1, sort_keys=True))
                H.append_event(ctx, "patches", task["id"], files=sorted(patches),
                               patches_sha=H.sha(json.dumps(patches, sort_keys=True)))
            if result["status"] == "BLOCKED":
                return {"id": task["id"], "outcome": "BLOCKED", "detail": result.get("blocked_reason", "")}
            try:
                with H.lock(ctx, "main_apply"):
                    summary = (process_test if task["type"] == "TEST" else process_implement)(ctx, task, result, patches)
            except H.HarnessError as exc:        # a patch that cannot be applied is a rejection, never a crash
                H.append_event(ctx, "rejected", task["id"], reasons=[str(exc)[:400]])
                return {"id": task["id"], "outcome": "REJECTED", "rejected": [str(exc)[:400]], "applied": []}
        if task["type"] == "IMPLEMENT" and summary.get("applied"):
            H.append_event(ctx, "complete", task["id"])
        return {"id": task["id"], "outcome": outcome_kind, **summary}
    if not result_path.exists():
        out = H.run_codex(ctx, task, runner=runner)
        outcome_kind = out.kind
        if out.kind not in ("OK", "BLOCKED"):
            return {"id": task["id"], "outcome": out.kind, "reset_at": out.reset_at, "detail": out.detail}
    result = json.loads(result_path.read_text(encoding="utf-8"))
    if result["status"] == "BLOCKED":
        H.append_event(ctx, "blocked", task["id"], reason=result.get("blocked_reason", ""))
        return {"id": task["id"], "outcome": "BLOCKED", "detail": result.get("blocked_reason", "")}
    summary = ingest_review(ctx, task, result)
    H.append_event(ctx, "complete", task["id"])
    return {"id": task["id"], "outcome": outcome_kind, **summary}


def run_pending(ctx, types: set[str] = frozenset({"REVIEW", "TEST", "IMPLEMENT"}), max_tasks: int = 10 ** 6,
                runner: Callable = None, loop: bool = False, log: Callable[[str], None] = print) -> list[dict]:
    """Run queued tasks. Stops on QUOTA (sleeping until the reset in loop mode, else exiting)."""
    import subprocess
    runner = runner or subprocess.run
    done: list[dict] = []
    idle = 0
    while True:
        todo = runnable(ctx, types)[: max_tasks - len(done)]
        stop = False
        reviews = [t for t in todo if t["type"] == "REVIEW"]
        others = [t for t in todo if t["type"] != "REVIEW"]
        if reviews:
            with cf.ThreadPoolExecutor(ctx.cfg["review_workers"]) as pool:
                results = list(pool.map(lambda t: execute(ctx, t, runner), reviews))
            done += results
            for r in results:
                log(f"{r['id']}: {r['outcome']}")
        else:
            results = []
        for t in others:
            r = execute(ctx, t, runner)
            done.append(r)
            results.append(r)
            log(f"{r['id']}: {r['outcome']}")
            if r["outcome"] == "QUOTA":
                break
        quota = [r for r in results if r["outcome"] == "QUOTA"]
        if quota:
            reset = max((r["reset_at"] for r in quota if r.get("reset_at")), default=None)
            if not loop:
                log(f"usage limit hit; resets at {reset}; stopping")
                return done
            wait = max((reset - ctx.now()).total_seconds(), ctx.cfg["idle_sleep_s"]) if reset else ctx.cfg["idle_sleep_s"]
            log(f"usage limit hit; sleeping {wait:.0f} s until {reset}")
            ctx.sleep(wait)
            continue
        if len(done) >= max_tasks or not loop:
            return done
        idle = idle + 1 if not todo else 0
        if idle >= 2:
            return done
        if not todo:
            ctx.sleep(ctx.cfg["idle_sleep_s"])
