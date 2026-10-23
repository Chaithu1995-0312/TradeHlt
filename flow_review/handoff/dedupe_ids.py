"""Make every task id in inbox/ unique. Keeps the lowest-priority-letter file (C, then B, then A order is NOT
used: the file that sorts first by lane letter C > B > A keeps its id), renames the rest to max+1.. and rewrites
the `id:` / `reply_to:` lines. Prints the old -> new map. Safe to re-run (no-op when ids are unique)."""
import collections
import pathlib
import re

INBOX = pathlib.Path(__file__).resolve().parent / "inbox"
KEEP_ORDER = {"C": 0, "B": 1, "A": 2, "D": 3}


def lane(path):
    m = re.match(r"T-[a-z]+-\d+_([A-Z])_", path.name)
    return m.group(1) if m else "Z"


def main():
    for agent in ("grok", "codex"):
        files = sorted((INBOX / agent).glob("T-*.md"))
        by_id = collections.defaultdict(list)
        for f in files:
            by_id[re.match(r"(T-[a-z]+-\d+)", f.name).group(1)].append(f)
        top = max(int(i.rsplit("-", 1)[1]) for i in by_id) if by_id else 0
        for tid, group in sorted(by_id.items()):
            if len(group) < 2:
                continue
            group.sort(key=lambda p: KEEP_ORDER.get(lane(p), 9))
            for f in group[1:]:
                top += 1
                new = f"T-{agent}-{top:03d}"
                text = f.read_text(encoding="utf-8")
                text = text.replace(f"id: {tid}\n", f"id: {new}\n", 1)
                text = text.replace(f"outbox/{tid}.reply.md", f"outbox/{new}.reply.md", 1)
                dest = f.with_name(f.name.replace(tid, new, 1))
                f.rename(dest)   # a rename, never a delete
                dest.write_text(text, encoding="utf-8", newline="\n")
                print(f"{f.name} -> {dest.name}")


if __name__ == "__main__":
    main()
