"""List EPIC-86 handoff tasks and their state. QUEUED = no reply file; REPLIED = reply exists;
CHECKED = a line `checked: <date>` was appended to the reply by Claude after cross-checking."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent


def main() -> None:
    rows = []
    for agent in ("codex", "grok"):
        for task in sorted((ROOT / "inbox" / agent).glob("T-*.md")):
            tid = re.match(r"(T-[a-z]+-\d+)", task.name).group(1)
            reply = ROOT / "outbox" / f"{tid}.reply.md"
            if not reply.exists():
                state = "QUEUED"
            else:
                text = reply.read_text(encoding="utf-8", errors="replace")
                state = "CHECKED" if re.search(r"^checked:", text, re.M) else "REPLIED"
                if "STATUS: BLOCKED" in text:
                    state += " (BLOCKED)"
            rows.append((agent, tid, state, task.name))
    for agent, tid, state, name in rows:
        print(f"{agent:6} {tid:12} {state:18} {name}")
    counts = {}
    for _, _, state, _ in rows:
        counts[state] = counts.get(state, 0) + 1
    print(counts)


if __name__ == "__main__":
    main()
