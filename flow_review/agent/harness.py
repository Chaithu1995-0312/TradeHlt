"""EPIC-86 Codex harness: typed tasks, fail-closed Codex runs, diff gate, test verification, audit ledger.

Library only (CLI is cli.py). Codex is the single worker agent; Claude is orchestrator and verifier. Rules this
module enforces (each has a test in tests/flow_review_agent/):
  * every task and every Codex result is JSON validated against flow_review/agent/schemas/;
  * a failed Codex run (quota, auth, timeout, crash, bad output) never writes a result and never overwrites one;
  * REVIEW runs read-only on the main repo; TEST/IMPLEMENT run workspace-write only in the disposable clone;
  * a Codex change reaches the main tree only through gate_diff + apply_and_verify (tests decide, then commit);
  * IMPLEMENT tasks exist only for bug ids in approvals.jsonl (the user approves fixes);
  * events.jsonl is append-only and hash-chained (verify_events detects edits).
"""
from __future__ import annotations

import datetime as _dt
import fnmatch
import glob
import hashlib
import json
import os
import pathlib
import re
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional

import jsonschema

HERE = pathlib.Path(__file__).resolve().parent
REQUIRED_KEYS = ("repo_path", "clone_path", "clone_ref", "python", "codex_glob", "model", "reasoning_effort",
                 "timeouts_s", "review_workers", "deny_globs", "max_diff_lines", "secret_patterns",
                 "quota_markers", "auth_markers", "reset_time_regex", "stale_lock_s", "idle_sleep_s",
                 "commit_trailer", "medium_plus", "bug_files", "ledger_files", "tier_prefix")
RESULT_SCHEMA = {"REVIEW": "review_result", "TEST": "test_result", "IMPLEMENT": "implement_result"}
TYPES = ("REVIEW", "TEST", "IMPLEMENT")


class HarnessError(RuntimeError):
    """Any rule violation. The harness never swallows one silently."""


# ── config / context ─────────────────────────────────────────────────────────

def load_config(path: pathlib.Path = HERE / "config.json") -> dict:
    cfg = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_KEYS if k not in cfg]
    if missing:
        raise HarnessError(f"config {path} missing required key(s): {missing} (no defaults)")
    for t in TYPES + ("pytest", "git"):
        if t not in cfg["timeouts_s"]:
            raise HarnessError(f"config timeouts_s missing {t!r}")
    return cfg


@dataclass
class Ctx:
    """Where the harness keeps its state. Tests build one over a temp dir."""
    cfg: dict
    home: pathlib.Path = HERE                     # holds tasks/ results/ events.jsonl approvals.jsonl
    schemas: pathlib.Path = HERE / "schemas"
    now: Callable[[], _dt.datetime] = field(default=lambda: _dt.datetime.now())
    sleep: Callable[[float], None] = field(default=time.sleep)

    @property
    def repo(self) -> pathlib.Path:
        return pathlib.Path(self.cfg["repo_path"])

    @property
    def clone(self) -> pathlib.Path:
        return pathlib.Path(self.cfg["clone_path"])

    @property
    def tasks(self) -> pathlib.Path:
        return self.home / "tasks"

    @property
    def results(self) -> pathlib.Path:
        return self.home / "results"

    @property
    def events(self) -> pathlib.Path:
        return self.home / "events.jsonl"

    @property
    def approvals(self) -> pathlib.Path:
        return self.home / "approvals.jsonl"

    def ensure(self) -> "Ctx":
        self.tasks.mkdir(parents=True, exist_ok=True)
        self.results.mkdir(parents=True, exist_ok=True)
        return self


# ── schemas ─────────────────────────────────────────────────────────────────

def load_schema(ctx: Ctx, name: str) -> dict:
    return json.loads((ctx.schemas / f"{name}.schema.json").read_text(encoding="utf-8"))


def validate(ctx: Ctx, obj, name: str) -> None:
    try:
        jsonschema.validate(obj, load_schema(ctx, name))
    except jsonschema.ValidationError as exc:
        raise HarnessError(f"{name} schema violation: {exc.message} at {list(exc.absolute_path)}") from exc


def codex_schema_file(ctx: Ctx, name: str) -> pathlib.Path:
    """The schema handed to `codex exec --output-schema`: same content without $schema/title annotations."""
    out = ctx.results / "_schemas" / f"{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    body = {k: v for k, v in load_schema(ctx, name).items() if k not in ("$schema", "title")}
    text = json.dumps(body, indent=1, sort_keys=True)
    if not out.exists() or out.read_text(encoding="utf-8") != text:
        out.write_text(text, encoding="utf-8", newline="\n")
    return out


# ── files: never-overwrite writes, atomic replace, locks ─────────────────────

def write_new(path: pathlib.Path, text: str) -> None:
    """Create a file that must not exist yet (O_EXCL). Raises FileExistsError instead of overwriting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def replace_atomic(path: pathlib.Path, text: str) -> None:
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


@contextmanager
def lock(ctx: Ctx, name: str):
    """Exclusive lock file under home/. A lock older than stale_lock_s is set aside (renamed) and retaken."""
    path = ctx.home / f".{name}.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + 60
    while True:
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
            os.write(fd, f"{os.getpid()} {time.time():.0f}".encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                age = time.time() - path.stat().st_mtime
            except FileNotFoundError:
                continue
            if age > ctx.cfg["stale_lock_s"]:
                os.replace(path, path.with_name(path.name + f".stale{int(time.time())}"))
                continue
            if time.monotonic() > deadline:
                raise HarnessError(f"lock {path} held for more than 60 s")
            time.sleep(0.05)
    try:
        yield
    finally:
        try:
            os.remove(path)   # our own lock file, never repo content
        except FileNotFoundError:
            pass


# ── events ledger (append-only, hash-chained) ────────────────────────────────

def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _last_hash(ctx: Ctx) -> str:
    if not ctx.events.exists():
        return "genesis"
    lines = [l for l in ctx.events.read_text(encoding="utf-8").splitlines() if l.strip()]
    return json.loads(lines[-1])["hash"] if lines else "genesis"


def append_event(ctx: Ctx, kind: str, task_id: str, **data) -> dict:
    with lock(ctx, "events"):
        body = {"ts": ctx.now().isoformat(timespec="seconds"), "kind": kind, "task": task_id, "prev": _last_hash(ctx),
                **data}
        body["hash"] = sha(json.dumps(body, sort_keys=True))
        with open(ctx.events, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(body, sort_keys=True) + "\n")
    return body


def read_events(ctx: Ctx) -> list[dict]:
    if not ctx.events.exists():
        return []
    return [json.loads(l) for l in ctx.events.read_text(encoding="utf-8").splitlines() if l.strip()]


def verify_events(ctx: Ctx) -> list[str]:
    """Return a list of problems (empty = chain intact)."""
    problems, prev = [], "genesis"
    for i, ev in enumerate(read_events(ctx)):
        body = {k: v for k, v in ev.items() if k != "hash"}
        if ev.get("prev") != prev:
            problems.append(f"line {i + 1}: prev mismatch")
        if sha(json.dumps(body, sort_keys=True)) != ev.get("hash"):
            problems.append(f"line {i + 1}: hash mismatch (edited)")
        prev = ev.get("hash")
    return problems


# CRLF working copies (autocrlf) must accept LF patches produced in the clone
APPLY_FLAGS = ("--whitespace=nowarn", "--ignore-whitespace")
TERMINAL = {"applied", "rejected", "false_alarm", "ingested", "blocked"}


def task_state(ctx: Ctx, task_id: str, events: Optional[list[dict]] = None) -> str:
    """Last lifecycle event for a task. 'queued' when only created; failures leave it retryable ('failed:*')."""
    state = "missing"
    for ev in events if events is not None else read_events(ctx):
        if ev["task"] == task_id:
            state = ev["kind"]
    return state


# ── tasks ────────────────────────────────────────────────────────────────────

def list_tasks(ctx: Ctx) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(ctx.tasks.glob("T-*.json"))]


def create_task(ctx: Ctx, *, type: str, dedupe_key: str, source_kind: str, source_ref: str, prompt: str,
                allowed_paths: list[str], tier: str, bug_ids: Iterable[str] = (), target_tests: Iterable[str] = (),
                regression: Iterable[str] = (), claimed_by: str = "codex") -> tuple[dict, bool]:
    """Idempotent: an existing task with the same dedupe_key is returned unchanged (created=False)."""
    ctx.ensure()
    with lock(ctx, "ids"):
        existing = list_tasks(ctx)
        for t in existing:
            if t["dedupe_key"] == dedupe_key:
                return t, False
        n = 1 + max((int(t["id"].rsplit("-", 1)[1]) for t in existing if t["type"] == type), default=0)
        task = {"id": f"T-{type}-{n:04d}", "type": type, "created": ctx.now().isoformat(timespec="seconds"),
                "dedupe_key": dedupe_key, "source": {"kind": source_kind, "ref": source_ref}, "prompt": prompt,
                "allowed_paths": list(allowed_paths), "tests": {"target": list(target_tests),
                                                               "regression": list(regression)},
                "bug_ids": list(bug_ids), "claimed_by": claimed_by, "tier": tier}
        validate(ctx, task, "task")
        write_new(ctx.tasks / f"{task['id']}.json", json.dumps(task, indent=1, sort_keys=True))
    append_event(ctx, "queued", task["id"], dedupe_key=dedupe_key, prompt_sha=sha(prompt))
    return task, True


def load_task(ctx: Ctx, task_id: str) -> dict:
    task = json.loads((ctx.tasks / f"{task_id}.json").read_text(encoding="utf-8"))
    validate(ctx, task, "task")
    return task


def claim(ctx: Ctx, task_id: str, by: str) -> dict:
    task = load_task(ctx, task_id)
    if task_state(ctx, task_id) in TERMINAL:
        raise HarnessError(f"{task_id} is finished; cannot claim")
    task["claimed_by"] = by
    validate(ctx, task, "task")
    replace_atomic(ctx.tasks / f"{task_id}.json", json.dumps(task, indent=1, sort_keys=True))
    append_event(ctx, "claimed", task_id, by=by)
    return task


# ── Codex invocation ─────────────────────────────────────────────────────────

@dataclass
class Outcome:
    kind: str                      # OK | QUOTA | AUTH | TIMEOUT | CRASH | SCHEMA_FAIL | BLOCKED
    detail: str = ""
    reset_at: Optional[_dt.datetime] = None
    result: Optional[dict] = None


def codex_binary(ctx: Ctx) -> str:
    found = glob.glob(os.path.expanduser(ctx.cfg["codex_glob"]))
    if not found:
        raise HarnessError(f"no codex binary matches {ctx.cfg['codex_glob']}")
    return max(found, key=os.path.getmtime)


def parse_reset(ctx: Ctx, text: str) -> Optional[_dt.datetime]:
    m = re.search(ctx.cfg["reset_time_regex"], text)
    if not m:
        return None
    t = _dt.datetime.strptime(re.sub(r"\s+", " ", m.group(1)).upper(), "%I:%M %p").time()
    now = ctx.now()
    at = now.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
    return at if at > now else at + _dt.timedelta(days=1)


def classify(ctx: Ctx, returncode: Optional[int], log_text: str) -> Optional[Outcome]:
    low = log_text.lower()
    if any(m.lower() in low for m in ctx.cfg["quota_markers"]):
        return Outcome("QUOTA", "usage limit", reset_at=parse_reset(ctx, log_text))
    if any(m.lower() in low for m in ctx.cfg["auth_markers"]):
        return Outcome("AUTH", "authentication error")
    if returncode not in (0, None):
        return Outcome("CRASH", f"exit {returncode}")
    return None


def codex_argv(ctx: Ctx, task: dict, out_tmp: pathlib.Path) -> tuple[list[str], pathlib.Path]:
    if task["type"] == "REVIEW":
        workdir, mode = ctx.repo, "read-only"
    else:
        workdir, mode = ctx.clone, "workspace-write"
    argv = [codex_binary(ctx), "exec", "-C", str(workdir), "-s", mode,
            "--output-schema", str(codex_schema_file(ctx, RESULT_SCHEMA[task["type"]])),
            "-o", str(out_tmp), "-m", ctx.cfg["model"], "-c", f"model_reasoning_effort={ctx.cfg['reasoning_effort']}",
            "--ephemeral", "-"]
    return argv, workdir


RULES = ("Rules: never read or print .env files; never run git commit, git push, git clean or git worktree commands; "
         "never delete files; edit only the paths listed under ALLOWED PATHS; when unsure, say so in the result "
         "instead of guessing. Your final answer must be a single JSON object matching the output schema.")


def full_prompt(task: dict) -> str:
    allowed = "\n".join(f"- {p}" for p in task["allowed_paths"]) or "- (none: read-only task)"
    return f"{task['prompt']}\n\nALLOWED PATHS:\n{allowed}\n\n{RULES}\n"


def run_codex(ctx: Ctx, task: dict, runner: Callable = subprocess.run) -> Outcome:
    """Run Codex once for a task. Writes results/<id>.json ONLY for a schema-valid DONE/BLOCKED result."""
    ctx.ensure()
    tid = task["id"]
    result_path = ctx.results / f"{tid}.json"
    if result_path.exists():
        raise HarnessError(f"{tid} already has a result; refusing to run again (never overwrite)")
    out_tmp = ctx.results / f"{tid}.out.tmp"
    if out_tmp.exists():
        os.replace(out_tmp, ctx.results / f"{tid}.out.stale{int(time.time())}")
    argv, workdir = codex_argv(ctx, task, out_tmp)
    prompt = full_prompt(task)
    log_path = ctx.results / f"{tid}.log"
    append_event(ctx, "started", tid, mode=argv[argv.index("-s") + 1], workdir=str(workdir))
    returncode = None
    try:
        proc = runner(argv, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                      timeout=ctx.cfg["timeouts_s"][task["type"]])
        returncode = proc.returncode
        log_text = (proc.stdout or "") + "\n--- stderr ---\n" + (proc.stderr or "")
    except subprocess.TimeoutExpired as exc:
        log_text = f"TIMEOUT after {exc.timeout} s\n{exc.stdout or ''}\n{exc.stderr or ''}"
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(f"\n=== attempt {ctx.now().isoformat(timespec='seconds')} ===\n{log_text}")
        append_event(ctx, "failed:TIMEOUT", tid)
        return Outcome("TIMEOUT", f"{exc.timeout} s")
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(f"\n=== attempt {ctx.now().isoformat(timespec='seconds')} rc={returncode} ===\n{log_text}")
    out_text = out_tmp.read_text(encoding="utf-8", errors="replace") if out_tmp.exists() else ""
    bad = None if out_text.strip() else classify(ctx, returncode, log_text)
    if bad is None and not out_text.strip():
        bad = Outcome("CRASH", f"no output (exit {returncode})")
    if bad is None:
        try:
            result = json.loads(out_text)
            validate(ctx, result, RESULT_SCHEMA[task["type"]])
        except (json.JSONDecodeError, HarnessError) as exc:
            bad = Outcome("SCHEMA_FAIL", str(exc)[:300])
    if bad is not None:
        if out_tmp.exists():
            os.replace(out_tmp, ctx.results / f"{tid}.rejected{int(time.time())}.txt")   # kept, never a result
        append_event(ctx, f"failed:{bad.kind}", tid, detail=bad.detail,
                     reset_at=bad.reset_at.isoformat() if bad.reset_at else None)
        return bad
    write_new(result_path, json.dumps(result, indent=1, sort_keys=True))
    os.remove(out_tmp)   # the validated copy now lives in results/<id>.json
    append_event(ctx, "result", tid, status=result["status"], result_sha=sha(json.dumps(result, sort_keys=True)))
    return Outcome("OK" if result["status"] == "DONE" else "BLOCKED", result.get("blocked_reason", ""), result=result)


# ── git / diff gate / verification ──────────────────────────────────────────

def git(ctx: Ctx, cwd: pathlib.Path, *args: str, check: bool = True, input: Optional[str] = None) -> str:
    proc = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", input=input, timeout=ctx.cfg["timeouts_s"]["git"])
    if check and proc.returncode:
        raise HarnessError(f"git {' '.join(args)} failed: {proc.stderr.strip()[:400]}")
    return proc.stdout


def prepare_clone(ctx: Ctx) -> set[str]:
    """Reset the clone to clone_ref and return the untracked files already present (never cleaned, never deleted)."""
    git(ctx, ctx.clone, "fetch", "-q", "origin")
    git(ctx, ctx.clone, "reset", "-q", "--hard", ctx.cfg["clone_ref"])
    return set(_untracked(ctx, ctx.clone))


def _untracked(ctx: Ctx, cwd: pathlib.Path) -> list[str]:
    return [l for l in git(ctx, cwd, "ls-files", "--others", "--exclude-standard").splitlines() if l]


def collect_patch(ctx: Ctx, before_untracked: set[str], before_hashes: dict[str, str]) -> tuple[str, list[str]]:
    """Patch of everything Codex changed in the clone: tracked edits + new/changed untracked files."""
    new = [p for p in _untracked(ctx, ctx.clone)
           if p not in before_untracked or _file_sha(ctx.clone / p) != before_hashes.get(p)]
    if new:
        git(ctx, ctx.clone, "add", "-N", "--", *new)
    try:
        patch = git(ctx, ctx.clone, "diff", "--binary", "HEAD")
        names = [l for l in git(ctx, ctx.clone, "diff", "--name-only", "HEAD").splitlines() if l]
    finally:
        if new:
            git(ctx, ctx.clone, "reset", "-q", "--", *new, check=False)
    return patch, names


def _file_sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""


def _match(path: str, patterns: Iterable[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, p) or fnmatch.fnmatchcase("/" + path, "/" + p) for p in patterns)


def gate_diff(ctx: Ctx, task: dict, patch: str, names: list[str]) -> list[str]:
    """Return reasons to reject (empty = pass). Checks path escape, allow list, deny list, size, secrets."""
    reasons = []
    if not names:
        reasons.append("empty diff")
    root = ctx.repo.resolve()
    for name in names:
        norm = name.replace("\\", "/")
        if norm.startswith("/") or ".." in pathlib.PurePosixPath(norm).parts:
            reasons.append(f"path escape: {name}")
            continue
        resolved = (root / norm).resolve()
        if root not in resolved.parents and resolved != root:
            reasons.append(f"path escape: {name}")
            continue
        if _match(norm, ctx.cfg["deny_globs"]):
            reasons.append(f"denied path: {name}")
        elif not _match(norm, task["allowed_paths"]):
            reasons.append(f"outside allowed_paths: {name}")
    added = [l[1:] for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++")]
    removed = [l for l in patch.splitlines() if l.startswith("-") and not l.startswith("---")]
    limit = ctx.cfg["max_diff_lines"][task["type"]]
    if len(added) + len(removed) > limit:
        reasons.append(f"diff too large: {len(added) + len(removed)} > {limit} lines")
    for pat in ctx.cfg["secret_patterns"]:
        if any(re.search(pat, l) for l in added):
            reasons.append(f"secret-like content matches {pat!r}")
    return reasons


def run_pytest(ctx: Ctx, nodeids: list[str], runxfail: bool) -> tuple[int, str]:
    argv = [ctx.cfg["python"], "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    # flow_review tests are isolated from the root conftest; any other test needs its normal conftest chain
    if nodeids and all(n.replace("\\", "/").startswith("tests/flow_review/") for n in nodeids):
        argv.append("--confcutdir=tests/flow_review")
    if runxfail:
        argv.append("--runxfail")
    proc = subprocess.run(argv + nodeids, cwd=str(ctx.repo), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=ctx.cfg["timeouts_s"]["pytest"])
    return proc.returncode, (proc.stdout or "")[-3000:] + (proc.stderr or "")[-1000:]


def _dirty(ctx: Ctx, names: list[str]) -> list[str]:
    out = git(ctx, ctx.repo, "status", "--porcelain", "--", *names)
    return [l[3:] for l in out.splitlines() if l.strip()]


def apply_and_verify(ctx: Ctx, task: dict, patch: str, names: list[str]) -> tuple[bool, str]:
    """Apply a gated patch to the main tree, run the task's tests, commit on success, reverse on failure."""
    dirty = _dirty(ctx, names)
    if dirty:
        return False, f"main tree has uncommitted changes on {dirty}: not touching another session's work"
    git(ctx, ctx.repo, "apply", "--check", *APPLY_FLAGS, "-", input=patch)
    git(ctx, ctx.repo, "apply", *APPLY_FLAGS, "-", input=patch)
    ok, why = False, ""
    try:
        if task["type"] == "TEST":
            targets = task["tests"]["target"] or [n for n in names if n.startswith("tests/")]
            rc_x, out_x = run_pytest(ctx, targets, runxfail=True)
            rc_n, out_n = run_pytest(ctx, targets, runxfail=False)
            if rc_x == 0:
                why = "test passes with --runxfail: claim not reproduced (false alarm)\n" + out_x
            elif rc_x != 1:
                why = f"test errored with --runxfail (rc={rc_x})\n" + out_x
            elif rc_n != 0:
                why = f"test is not a clean strict xfail in a normal run (rc={rc_n})\n" + out_n
            else:
                ok = True
        else:
            rc_t, out_t = run_pytest(ctx, task["tests"]["target"], runxfail=False)
            reg = task["tests"]["regression"]
            rc_r, out_r = run_pytest(ctx, reg, runxfail=False) if reg else (0, "")
            if rc_t != 0:
                why = f"target test still fails (rc={rc_t})\n" + out_t
            elif rc_r != 0:
                why = f"regression set red (rc={rc_r})\n" + out_r
            else:
                ok = True
        if ok:
            msg = (f"EPIC-86 harness {task['id']}: {task['type'].lower()} for {', '.join(task['bug_ids']) or 'n/a'}"
                   f" [nolog]\n\n{ctx.cfg['commit_trailer']}\n")
            git(ctx, ctx.repo, "add", "--", *names)
            git(ctx, ctx.repo, "commit", "--no-verify", "-q", "-F", "-", "--", *names, input=msg)
            why = git(ctx, ctx.repo, "rev-parse", "--short", "HEAD").strip()
        return ok, why
    finally:
        if not ok:
            # reverse the patch: tracked files are restored, files the patch created are removed again
            git(ctx, ctx.repo, "apply", "-R", *APPLY_FLAGS, "-", input=patch, check=False)


# ── bug rows / ledgers ───────────────────────────────────────────────────────

def _bug_file(ctx: Ctx, bug_id: str) -> pathlib.Path:
    for prefix in sorted(ctx.cfg["bug_files"], key=len, reverse=True):
        if bug_id.startswith(prefix):
            return ctx.repo / ctx.cfg["bug_files"][prefix]
    raise HarnessError(f"no bug file for {bug_id}")


def read_jsonl(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def write_jsonl(path: pathlib.Path, rows: list[dict]) -> None:
    replace_atomic(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def update_bug(ctx: Ctx, bug_id: str, **fields) -> None:
    path = _bug_file(ctx, bug_id)
    with lock(ctx, "rows"):
        rows = read_jsonl(path)
        hit = [r for r in rows if r.get("id") == bug_id]
        if not hit:
            raise HarnessError(f"{bug_id} not in {path.name}")
        hit[0].update(fields)
        write_jsonl(path, rows)


def severity(row: dict) -> str:
    raw = row.get("my_severity") or row.get("severity") or row.get("grok_severity") or "low"
    return str(raw).split()[0].lower()[:4].replace("medi", "med").replace("high", "high")


def is_open_medium_plus(ctx: Ctx, row: dict) -> bool:
    v = str(row.get("verdict", "")).upper()
    sev = severity(row)
    return (v.startswith(("CONFIRMED", "UNSURE")) and any(sev.startswith(s) for s in ctx.cfg["medium_plus"])
            and not str(row.get("fix_status") or "").upper().startswith(("FIXED", "CLOSED")))
