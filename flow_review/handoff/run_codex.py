"""Run queued Codex tasks headless, one at a time, in the standalone clone (Codex cannot write .git, so it only
creates test files; the tracker/orchestrator imports, re-runs and commits them).
A task is queued when it has no outbox reply and no `.running` marker.
Usage: venv\\Scripts\\python.exe flow_review\\handoff\\run_codex.py [--max N]
"""
import argparse
import pathlib
import re
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parent
CLONE = "C:/Tradelatest-codex-clone"
# The bin/<hash> directory changes when the Codex app updates: take the newest codex.exe.
CODEX = max((pathlib.Path.home() / "AppData/Local/OpenAI/Codex/bin").glob("*/codex.exe"),
            key=lambda p: p.stat().st_mtime)
OUTBOX = (ROOT / "outbox").as_posix()


def queued():
    out = []
    for task in sorted((ROOT / "inbox" / "codex").glob("T-codex-*.md")):
        tid = re.match(r"(T-codex-\d+)", task.name).group(1)
        if (ROOT / "outbox" / f"{tid}.reply.md").exists() or (ROOT / "outbox" / f"{tid}.running").exists():
            continue
        out.append((tid, task))
    return out


def run(tid, task):
    marker = ROOT / "outbox" / f"{tid}.running"
    marker.write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
    prompt = (f"Read {task.as_posix()} and do exactly what it says, with ONE override: work in THIS directory, "
              "a standalone clone of the repo (refresh nothing; it already contains every row and file the prompt "
              "mentions). Skip every SETUP step about worktrees, git worktree add, git merge or fast-forward. Do not "
              "touch D:/Tradelatest. You cannot write .git: do NOT commit; create the test files and list them. "
              "Your final message is saved as the reply file: the list of files created, node ids with pass/fail "
              "under --runxfail, the section 3 reply block, then a last line STATUS: DONE (or STATUS: BLOCKED - reason).")
    log = ROOT / "outbox" / f"{tid}.codex.log"
    try:
        with open(log, "w", encoding="utf-8") as fh:
            subprocess.run([str(CODEX), "exec", "-C", CLONE, "-s", "workspace-write", "--add-dir", OUTBOX,
                            "-o", f"{OUTBOX}/{tid}.reply.md", prompt],
                           stdout=fh, stderr=subprocess.STDOUT, timeout=5400)
    except subprocess.TimeoutExpired:
        (ROOT / "outbox" / f"{tid}.reply.md").write_text("STATUS: BLOCKED - timeout 5400 s\n", encoding="utf-8")
    marker.unlink()    # runner's own lock file
    return tid


def refresh_clone():
    """Between tasks only: bring the clone to origin/semanticos_impl so new prompts/rows are visible to Codex.
    reset --hard is safe here: Codex never edits tracked files, and the tracker imports its new test files as
    byte-identical commits (an untracked test that collides is overwritten by the identical committed copy)."""
    for cmd in (["fetch", "-q", "origin"], ["reset", "--hard", "-q", "origin/semanticos_impl"]):
        subprocess.run(["git", "-C", CLONE] + cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=10 ** 6)
    ap.add_argument("--loop", action="store_true",
                    help="keep re-scanning until the queue is empty twice in a row (sleep 120 s when empty)")
    a = ap.parse_args()
    idle = 0
    while True:
        if a.loop:
            refresh_clone()
        todo = queued()[: a.max]
        for tid, task in todo:
            print(time.strftime("%H:%M:%S"), "start", tid, flush=True)
            run(tid, task)
            print(time.strftime("%H:%M:%S"), "done ", tid, flush=True)
        if not a.loop:
            break
        idle = idle + 1 if not todo else 0
        if idle >= 2:
            break
        time.sleep(120 if not todo else 0)


if __name__ == "__main__":
    main()
