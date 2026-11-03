"""Run queued Grok tasks headless. Read-only (`--permission-mode plan`): Grok never edits files; this runner
writes the reply. A task is queued when it has no outbox reply and no `.running` marker.
Usage: venv\\Scripts\\python.exe flow_review\\handoff\\run_grok.py --workers 3 [--max N] [--lanes A,B,C,D]
"""
import argparse
import concurrent.futures as cf
import pathlib
import re
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parents[1]
GROK = pathlib.Path.home() / ".grok" / "bin" / "grok.exe"
PRIORITY = {"A": 0, "B": 1, "C": 2, "D": 3}


def queued(lanes):
    out = []
    for task in sorted((ROOT / "inbox" / "grok").glob("T-grok-*.md")):
        m = re.match(r"(T-grok-\d+)_([A-Z])_", task.name)
        tid, lane = (m.group(1), m.group(2)) if m else (re.match(r"(T-grok-\d+)", task.name).group(1), "Z")
        if lane not in lanes and lane != "Z":
            continue
        if (ROOT / "outbox" / f"{tid}.reply.md").exists() or (ROOT / "outbox" / f"{tid}.running").exists():
            continue
        out.append((PRIORITY.get(lane, 9), task.name, tid, task))
    return [(tid, task) for _, _, tid, task in sorted(out)]


def run(tid, task):
    marker = ROOT / "outbox" / f"{tid}.running"
    marker.write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
    prompt = (f"Read {task.as_posix()} and do exactly what it says. Do not edit any file. Do NOT run any "
              "command or code (shell, python, pytest): this session cannot ask for approval, so use only file "
              "reading and search, and mark anything you could not verify by running as unverified. Print the "
              "full reply (all sections) as your final answer, ending with the STATUS line.")
    try:
        res = subprocess.run([str(GROK), "-p", prompt, "--permission-mode", "plan", "--output-format", "plain"],
                             cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", timeout=2400)
        text = res.stdout or ""
        if "STATUS:" not in text:
            text += f"\n\nSTATUS: BLOCKED - no STATUS line (exit {res.returncode}) {res.stderr[-300:]}\n"
    except subprocess.TimeoutExpired:
        text = "STATUS: BLOCKED - timeout 2400 s\n"
    reply = ROOT / "outbox" / f"{tid}.reply.md"
    # Never write an error stub as a reply (402 = Grok balance exhausted) and never overwrite an existing reply:
    # a stub looks like a finished task and hides the pending work (2026-10-26 incident).
    if "402 Payment Required" in text or "usage balance exhausted" in text:
        marker.unlink()
        raise SystemExit(f"Grok balance exhausted at {tid}; stopping the runner, no reply written")
    if reply.exists():
        marker.unlink()
        return tid, 0
    reply.write_text(text, encoding="utf-8", newline="\n")
    marker.unlink()    # runner's own lock file
    return tid, len(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--max", type=int, default=10 ** 6)
    ap.add_argument("--lanes", default="A,B,C,D")
    ap.add_argument("--loop", action="store_true", help="keep re-scanning until the queue is empty twice in a row")
    a = ap.parse_args()
    idle = 0
    while True:
        todo = queued(set(a.lanes.split(",")))[: a.max]
        print(f"{len(todo)} task(s) queued", flush=True)
        with cf.ThreadPoolExecutor(a.workers) as pool:
            for tid, n in pool.map(lambda t: run(*t), todo):
                print(f"{time.strftime('%H:%M:%S')} {tid} reply {n} bytes", flush=True)
        if not a.loop:
            break
        idle = idle + 1 if not todo else 0
        if idle >= 2:
            break
        time.sleep(120 if not todo else 0)


if __name__ == "__main__":
    main()
