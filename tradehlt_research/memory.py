"""Bounded lexical retrieval from explicit local research memory snapshots."""
from dataclasses import dataclass
from pathlib import Path
import re

from .evidence import digest

WORDS = re.compile(r"[\w-]+")
MAX_BYTES = 1_000_000
MAX_FILES = 12
MAX_EXCERPT = 1600


@dataclass(frozen=True)
class Memory:
    entries: tuple
    sources: tuple

    @classmethod
    def load(cls, paths):
        if len(paths) > MAX_FILES:
            raise ValueError("At most 12 explicit memory files")
        records, sources, seen = [], [], set()
        for path in paths:
            p = Path(path)
            if not p.is_file() or p.suffix.lower() not in (".md", ".txt", ".json", ".jsonl"):
                raise ValueError("Memory must be a text research file")
            with p.open("rb") as f:
                raw = f.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("Memory file exceeds 1 MB; use a curated checkpoint")
            sha = digest(raw)
            if sha in seen:
                continue
            seen.add(sha)
            sources.append({"file": p.name, "sha256": sha})
            title = ""
            for i, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("#"):
                    title = line.lstrip("#").strip()[:160]
                # Keep repeated table headers and separator rows out of search results.
                if re.fullmatch(r"[|\s:-]+", line):
                    continue
                for start in range(0, len(line), MAX_EXCERPT):
                    excerpt = line[start:start+MAX_EXCERPT]
                    records.append({"id": f"M-{sha[:16]}-{i}-{start}", "file": p.name,
                                    "sha256": sha, "line": i, "character_offset": start,
                                    "heading": title, "excerpt": excerpt,
                                    "trust": "historical_note_unverified"})
        return cls(tuple(records), tuple(sources))

    def search(self, query, limit=3):
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 240:
            raise ValueError("Memory query must contain 1 to 240 characters")
        if type(limit) is not int or not 1 <= limit <= 5:
            raise ValueError("Memory limit must be 1 to 5")
        words = set(WORDS.findall(query.lower()))
        ranked = []
        for item in self.entries:
            hay = set(WORDS.findall((item["heading"] + " " + item["excerpt"]).lower()))
            score = len(words & hay)
            if score:
                ranked.append((score, item))
        return [x for _, x in sorted(ranked, key=lambda t: (-t[0], t[1]["id"]))[:limit]]
