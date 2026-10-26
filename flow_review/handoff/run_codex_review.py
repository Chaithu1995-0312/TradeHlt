"""First-pass reviewer fallback: run the pending `inbox/grok/` review tasks with Codex (read-only) while Grok's
balance is exhausted. Same task files, same reply path (`outbox/<id>.reply.md`), first line records the reviewer.
Codex is read-only here (`-s read-only`): it reads the packet and the repo and prints the review; it edits nothing.
Never overwrites an existing reply and never writes an error stub as a reply.
Usage: venv\\Scripts\\python.exe flow_review\\handoff\\run_codex_review.py --workers 3 [--max N] [--lanes A,B,C,D] [--loop]
"""
import argparse
import concurrent.futures as cf
import pathlib
import re
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parents[1]
CODEX = max((pathlib.Path.home() / "AppData/Local/OpenAI/Codex/bin").glob("*/codex.exe"),
            key=lambda p: p.stat().st_mtime)
PRIORITY = {"A": 0, "B": 1, "C": 2, "D": 3}
ERRORS = ("usage limit", "rate limit", "402 Payment", "quota", "Unauthorized", "401")


def queued(lanes):
    out = []
    for task in sorted((ROOT / "inbox" / "grok").glob("T-grok-*.md")):
        m = re.match(r"(T-grok-\d+)_([A-Z])_", task.name)
        tid = re.match(r"(T-grok-\d+)", task.name).group(1)
        lane = m.group(2) if m else "D"
        if lane not in lanes:
            continue
        if (ROOT / "outbox" / f"{tid}.reply.md").exists() or (ROOT / "outbox" / f"{tid}.running").exists():
            continue
        out.append((PRIORITY.get(lane, 9), task.name, tid, task))
    return [(tid, task) for _, _, tid, task in sorted(out)]


def run(tid, task):
    marker = ROOT / "outbox" / f"{tid}.running"
    marker.write_text("codex-review " + time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
    tmp = ROOT / "outbox" / f"{tid}.codex-review.tmp"
    prompt = (f"Read {task.as_posix()} and do exactly what it says. You are in READ-ONLY mode: do not edit, create "
              "or delete any file and do not run tests or scripts; use only file reading and search. Anything you "
              "could not verify by reading, mark as unverified. Your final message is the full reply (all sections, "
              "one per packet) ending with the line STATUS: DONE.")
    text = ""
    try:
        res = subprocess.run([str(CODEX), "exec", "-C", str(REPO), "-s", "read-only", "-o", str(tmp), prompt],
                             capture_output=True, text=True, encoding="utf-8", timeout=2700)
        if tmp.exists():
            text = tmp.read_text(encoding="utf-8", errors="replace")
        blob = (res.stdout or "") + (res.stderr or "")[-2000:]
        if not text.strip() and any(e in blob for e in ERRORS):
            marker.unlink()
            raise SystemExit(f"Codex unavailable at {tid} (usage/auth error); stopping, no reply written")
    except subprocess.TimeoutExpired:
        marker.unlink()
        return tid, 0           # leave the task pending, write nothing
    if tmp.exists():
        tmp.rename(ROOT / "outbox" / f"{tid}.codex-review.out")   # keep the raw output, never delete
    if "STATUS: DONE" not in text:
        marker.unlink()
        return tid, 0           # incomplete: leave pending rather than record a half review
    reply = ROOT / "outbox" / f"{tid}.reply.md"
    if not reply.exists():
        reply.write_text("reviewer: codex (read-only fallback while Grok balance was exhausted)\n\n" + text.rstrip() + "\n",
                         encoding="utf-8", newline="\n")
    marker.unlink()
    return tid, len(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--max", type=int, default=10 ** 6)
    ap.add_argument("--lanes", default="A,B,C,D")
    ap.add_argument("--loop", action="store_true")
    a = ap.parse_args()
    idle = 0
    while True:
        todo = queued(set(a.lanes.split(",")))[: a.max]
        print(f"{time.strftime('%H:%M:%S')} {len(todo)} task(s) queued", flush=True)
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
