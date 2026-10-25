"""T-codex-042: synthetic indexes and external-service doubles only."""
from types import SimpleNamespace
import json
import sqlite3
import pytest
from _t041_support import sandbox, retrieval_config, document


def chunk(cid, filepath="src/probe.py", **changes):
    row = dict(chunk_id=cid, text="alpha beta gamma delta epsilon zeta theta iota kappa",
               filepath=filepath, token_count=9, truth_class="CURRENT", authority_rank=1,
               lifecycle_status="LIVE", status_evidence="", heading="", symbols="", ids="",
               content_sha=cid, start_line=1, end_line=2)
    row.update(changes)
    return row


@pytest.fixture
def index_pair(sandbox):
    """Unit-test Python backend logic with a SQL double; no DuckDB dependency.

    SQLite executes the fixture SELECTs, WHEREs and LIMITs. The adapter translates
    only DuckDB's case-insensitive LIKE, BIGINT count cast and list parameter.
    These tests concern Python ordering/filtering/term accumulation, not Parquet IO.
    """
    from retrieval.lexical import LexicalIndex
    connections = []

    class SQLDouble:
        def __init__(self):
            self.raw = sqlite3.connect(":memory:")

        def execute(self, sql, params=()):
            sql = sql.replace(" ILIKE ", " LIKE ").replace("::BIGINT", "")
            sql = sql.replace("UNNEST(?::VARCHAR[])", "value FROM json_each(?)")
            params = [json.dumps(p) if isinstance(p, list) else p for p in params]
            self.cursor = self.raw.execute(sql, params)
            self.description = self.cursor.description
            return self

        def fetchall(self):
            return self.cursor.fetchall()

        def close(self):
            self.raw.close()

    def build(rows, **config_changes):
        cfg = retrieval_config(sandbox, **config_changes)
        memory, parquet = LexicalIndex(cfg), LexicalIndex(cfg)
        memory._chunks = {r["chunk_id"]: r for r in rows}
        memory._backend = "jsonl"
        memory._loaded = True
        con = SQLDouble()
        columns = list(rows[0])
        con.execute("CREATE TABLE chunks (" + ", ".join(columns) + ")")
        con.raw.executemany("INSERT INTO chunks VALUES (" + ",".join("?" for _ in columns) + ")",
                            [[row[c] for c in columns] for row in rows])
        connections.append(con)
        parquet._con, parquet._backend, parquet._loaded = con, "parquet", True
        return memory, parquet

    yield build
    for con in connections:
        con.close()


def hit(cid, truth_class="CURRENT", score=1., **changes):
    from retrieval.lexical import LexicalHit
    row = chunk(cid, truth_class=truth_class, **changes)
    row.pop("token_count")
    return LexicalHit(**row, score=score, bm25=score)


def retriever(root, monkeypatch, main, backfill):
    from retrieval import retriever as module
    calls = []

    def search(query, **kwargs):
        calls.append(kwargs)
        if kwargs.get("truth_class_filter"):
            # Respect the actual caller's historical policy.
            return [h for h in backfill if kwargs["include_historical"] or h.truth_class != "HISTORICAL"]
        return main

    index = SimpleNamespace(search=search, lookup_records=lambda q: [])
    monkeypatch.setattr(module, "detect_divergences", lambda *a, **k: [])
    return module.Retriever(index, retrieval_config(root)), calls


def vector(root, monkeypatch, *, legacy_config=True):
    from retrieval.vector_store import VectorStore
    from retrieval import embedding
    cfg = retrieval_config(root)
    if legacy_config:
        # Isolate FRC-401; these absent settings are not the contract under test.
        cfg.structural_boost, cfg.hybrid_alpha = 1., .5
    collection = SimpleNamespace(upsert=lambda **k: None,
        query=lambda **k: {"ids": [[]], "documents": [[]], "metadatas": [[]]})
    store = VectorStore(cfg)
    monkeypatch.setattr(store, "_get_collection", lambda: collection)
    monkeypatch.setattr(store, "_get_client", lambda: SimpleNamespace(delete_collection=lambda name: None))
    monkeypatch.setattr(embedding, "Embedder", lambda cfg: SimpleNamespace(embed=lambda text: [1., 0.]))
    return store


def add(store, root, cid="old", text="uniqueword", domain="CURRENT", heading=""):
    from retrieval.chunking import Chunk
    doc = document(root, text, name=cid + ".md")
    c = Chunk(doc.path, domain, cid, text, 1, 1, heading=heading)
    store.add_chunks([c], [[1., 0.]], doc)
    return c, doc
