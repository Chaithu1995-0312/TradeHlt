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
METHODS = ("tfidf", "semantic", "hybrid")
FUSION_DEPTH = 20
RRF_K = 60


def reciprocal_rank_fusion(lexical, semantic, limit):
    """Standard equal-weight reciprocal-rank fusion; do not mix raw score scales."""
    scores, records = {}, {}
    for ranking in (lexical, semantic):
        for rank, item in enumerate(ranking, 1):
            cid = item["id"]
            scores[cid] = scores.get(cid, 0.) + 1 / (RRF_K + rank)
            records[cid] = item
    ordered = sorted(scores, key=lambda cid:(-scores[cid],cid))[:limit]
    return [{**records[cid], "retrieval_score":scores[cid],
             "retrieval_method":"hybrid_rrf"} for cid in ordered]


@dataclass(frozen=True)
class Memory:
    entries: tuple
    sources: tuple
    vectorizer: object = field(default=None, repr=False, compare=False)
    index: object = field(default=None, repr=False, compare=False)
    method: str = "tfidf"
    semantic_index: object = field(default=None, repr=False, compare=False)

    @classmethod
    def load(cls, paths, *, method="tfidf", embedding_model=None):
        if len(paths) > MAX_FILES:
            raise ValueError("At most 12 explicit memory files")
        if method not in METHODS or (method == "tfidf") != (embedding_model is None):
            raise ValueError("Semantic/hybrid retrieval requires --embedding-model; TF-IDF does not")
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
        dense = None
        if method != "tfidf":
            from .semantic import SemanticIndex
            dense = SemanticIndex(records,embedding_model)
        return cls(tuple(records), tuple(sources), vectorizer, index, method, dense)

    @property
    def backend(self):
        backend = {"name":"sklearn_tfidf_cosine" if self.method=="tfidf" else
                   "sentence_transformers_chroma" if self.method=="semantic" else "hybrid_rrf",
                   "version":sklearn.__version__, "method":self.method,
                   "ngram_range":[1,2], "scope":"explicit_memory_only"}
        if self.semantic_index is not None:
            backend["semantic"] = self.semantic_index.info
            backend["fusion"] = {"algorithm":"reciprocal_rank_fusion","k":RRF_K,
                                 "candidate_depth":FUSION_DEPTH,"weights":"equal"}
        return backend

    def close(self):
        if self.semantic_index is not None:
            self.semantic_index.close()

    @staticmethod
    def validate_query(query,limit):
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 240:
            raise ValueError("Memory query must contain 1 to 240 characters")
        if type(limit) is not int or not 1 <= limit <= 5:
            raise ValueError("Memory limit must be 1 to 5")

    def _tfidf(self,query,limit):
        if self.index is None:
            return []
        vector = self.vectorizer.transform([query])
        if vector.nnz == 0:
            return []
        scores = cosine_similarity(vector, self.index).ravel()
        ranked = sorted((i for i, score in enumerate(scores) if score > 0),
                        key=lambda i: (-scores[i], self.entries[i]["id"]))[:limit]
        return [{**self.entries[i], "retrieval_score":float(scores[i]),
                 "retrieval_method":"tfidf"} for i in ranked]

    def compare(self,query,limit=3):
        """Evaluate all configured methods against the same immutable corpus."""
        self.validate_query(query,limit)
        lexical = self._tfidf(query,FUSION_DEPTH if self.semantic_index is not None else limit)
        results = {"tfidf":lexical[:limit]}
        if self.semantic_index is not None:
            semantic = self.semantic_index.search(query,FUSION_DEPTH)
            results["semantic"] = semantic[:limit]
            results["hybrid"] = reciprocal_rank_fusion(lexical,semantic,limit)
        return results

    def search(self,query,limit=3):
        self.validate_query(query,limit)
        if self.method=="tfidf":
            return self._tfidf(query,limit)
        return self.compare(query,limit)[self.method]
