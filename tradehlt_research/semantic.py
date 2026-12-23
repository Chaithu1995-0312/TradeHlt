"""Offline Sentence Transformers + Chroma retrieval.

Unlike the repo-wide persistent index, this adapter accepts only the explicit
memory snapshot. It never sends text to a server or opens a shared collection.
"""
import hashlib
from importlib.metadata import version
import math
from pathlib import Path
from uuid import uuid4

import numpy as np


def model_identity(path):
    if not Path(path).is_dir():
        raise ValueError(f"No embedding model saved at {path}. Save it once with: python -c "
                         "\"from sentence_transformers import SentenceTransformer as S; "
                         f"S('all-MiniLM-L6-v2').save('{Path(path).as_posix()}')\"")
    folder = Path(path).resolve(strict=True)
    if not folder.is_dir() or not (folder / "modules.json").is_file():
        raise ValueError("Use an explicitly saved local Sentence Transformers model directory")
    manifest = hashlib.sha256()
    count = 0
    for file in sorted(folder.rglob("*")):
        if file.is_symlink():
            raise ValueError("Use a self-contained saved embedding model (no symlinks)")
        if file.is_dir():
            continue
        if not file.is_file():
            raise ValueError("Unsupported file in local embedding model")
        sha = hashlib.sha256()
        with file.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(block)
        manifest.update(file.relative_to(folder).as_posix().encode("utf-8") + b"\0" + sha.digest())
        count += 1
    return folder, {"model_folder":folder.name, "model_tree_sha256":manifest.hexdigest(),
                    "model_files":count}


def local_libraries():
    try:
        from sentence_transformers import SentenceTransformer
        import chromadb
        from chromadb.config import Settings
    except ImportError:
        raise ValueError("Required packages are missing (sentence-transformers, chromadb). Run: pip install ./tradehlt_research") from None
    return SentenceTransformer, chromadb, Settings


class SemanticIndex:
    """One unique, ephemeral Chroma collection; precomputed local vectors only."""

    def __init__(self, entries, path):
        if not entries:
            raise ValueError("Semantic retrieval requires nonempty reviewed memory")
        folder, identity = model_identity(path)
        factory, chroma, settings = local_libraries()
        self.entries = {item["id"]:item for item in entries}
        if len(self.entries) != len(entries):
            raise ValueError("Duplicate memory IDs")
        self.client = None
        self.collection = None
        self.name = "tradehlt-research-" + uuid4().hex
        self.dimension = None
        try:
            self.model = factory(str(folder), device="cpu", local_files_only=True,
                                 trust_remote_code=False)
            if model_identity(folder)[1] != identity:
                raise ValueError("Embedding model changed while being loaded")
            self.client = chroma.EphemeralClient(settings=settings(anonymized_telemetry=False))
            self.collection = self.client.create_collection(
                name=self.name, embedding_function=None,
                configuration={"hnsw":{"space":"cosine"}})
            rows = list(entries)
            for start in range(0, len(rows), 256):
                batch = rows[start:start+256]
                vectors = self.encode([item["excerpt"] for item in batch])
                # Store IDs and numeric vectors only. Text and evidence metadata
                # are resolved back to the immutable in-process source snapshot.
                self.collection.add(ids=[item["id"] for item in batch],
                                    embeddings=vectors)
            if self.collection.count() != len(entries):
                raise ValueError("Semantic index does not match the selected memory")
            self.info = {**identity, "sentence_transformers":version("sentence-transformers"),
                         "chromadb":version("chromadb"), "dimension":self.dimension,
                         "index":"ephemeral_chroma", "distance":"cosine", "device":"cpu",
                         "local_files_only":True}
        except Exception as error:
            if self.collection is not None:
                self.close()
            if isinstance(error, ValueError):
                raise
            raise ValueError("Semantic index initialization failed: " + type(error).__name__) from error

    def encode(self, text):
        encoded = self.model.encode(text, batch_size=32, convert_to_numpy=True,
                                    normalize_embeddings=True, show_progress_bar=False)
        matrix = np.asarray(encoded, dtype=float)
        if (matrix.ndim != 2 or matrix.shape[0] != len(text) or matrix.shape[1] < 1
                or not np.isfinite(matrix).all() or np.any(np.linalg.norm(matrix, axis=1) == 0)):
            raise ValueError("Invalid embedding shape or numeric values")
        if self.dimension is None:
            self.dimension = int(matrix.shape[1])
        if matrix.shape[1] != self.dimension:
            raise ValueError("Embedding dimension changed")
        return matrix.tolist()

    def search(self, query, count):
        if self.collection is None:
            raise ValueError("Semantic collection is closed")
        n = min(count,len(self.entries))
        try:
            result = self.collection.query(query_embeddings=self.encode([query]),
                                           n_results=n, include=["distances"])
            ids, distances = result["ids"][0],result["distances"][0]
            if len(ids) != n or len(distances) != n or len(ids) != len(set(ids)):
                raise ValueError("Unexpected result count or duplicate semantic IDs")
            hits = []
            for cid, distance in zip(ids,distances):
                if cid not in self.entries or not isinstance(distance, (int,float)) or not math.isfinite(distance) or not -1e-5 <= distance <= 2.00001:
                    raise ValueError("Unexpected semantic ID or cosine distance")
                similarity = max(-1.,min(1.,1.-distance))
                hits.append({**self.entries[cid], "retrieval_score":similarity,
                             "retrieval_method":"semantic"})
            return sorted(hits,key=lambda item:(-item["retrieval_score"],item["id"]))
        except Exception as error:
            if isinstance(error, ValueError):
                raise
            raise ValueError("Semantic query failed: " + type(error).__name__) from error

    def close(self):
        if self.collection is not None:
            self.client.delete_collection(self.name)
            self.collection = None
