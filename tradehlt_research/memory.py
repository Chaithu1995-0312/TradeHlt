"""Scoped TF-IDF/cosine retrieval using the existing project's scikit-learn stack."""
from dataclasses import dataclass, field
from pathlib import Path
import re

import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .evidence import digest

WORDS = re.compile(r"[\w-]+")
MAX_BYTES = 1_000_000
MAX_FILES = 12
MAX_EXCERPT = 1600
MAX_CHUNKS = 20_000


@dataclass(frozen=True)
class Memory:
    entries: tuple
    sources: tuple
    vectorizer: object = field(default=None, repr=False, compare=False)
    index: object = field(default=None, repr=False, compare=False)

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
                    if len(records) > MAX_CHUNKS:
                        raise ValueError("Too many memory chunks; use curated checkpoints")
        # Fit only explicitly selected memory snapshots, never the repository
        # corpus or a protected test window. Keep governed IDs such as AN-031
        # intact and use standard TF-IDF rather than hand-written similarity.
        vectorizer = TfidfVectorizer(token_pattern=r"(?u)\b[\w-]+\b",
                                     ngram_range=(1, 2))
        usable = any(re.search(r"(?u)\b[\w-]+\b", row["excerpt"]) for row in records)
        index = vectorizer.fit_transform([row["excerpt"] for row in records]) if usable else None
        return cls(tuple(records), tuple(sources), vectorizer, index)

    @property
    def backend(self):
        return {"name":"sklearn_tfidf_cosine", "version":sklearn.__version__,
                "ngram_range":[1,2], "scope":"explicit_memory_only"}

    def search(self, query, limit=3):
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 240:
            raise ValueError("Memory query must contain 1 to 240 characters")
        if type(limit) is not int or not 1 <= limit <= 5:
            raise ValueError("Memory limit must be 1 to 5")
        if self.index is None:
            return []
        vector = self.vectorizer.transform([query])
        if vector.nnz == 0:
            return []
        scores = cosine_similarity(vector, self.index).ravel()
        ranked = sorted((i for i, score in enumerate(scores) if score > 0),
                        key=lambda i: (-scores[i], self.entries[i]["id"]))[:limit]
        return [{**self.entries[i], "retrieval_score":float(scores[i])} for i in ranked]
