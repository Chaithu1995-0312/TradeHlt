I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is six semantic reviews. I'll read the surrounding source those snippets depend on, and I won't run anything.Review of all six packets in `flow_review/packets/C_batch21.md`. Source was read; nothing was executed, so DuckDB and Chroma runtime behaviour is marked UNVERIFIED. Line numbers are the current file.

## PACKET C-0169

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/retrieval/lexical.py:809-818 | `_file_route_from_parquet` marks files from `route_ids[:8]` first. When `len(routed) >= max_files` the stem loop breaks. `_file_route_extra_chunks` (743-753) says this stage prefers path-component matches so architecture questions reach `TRADING_SYSTEM_FRAMEWORK.md`. The memory sibling (867-891) collects stems first and only then slices to `max_files`. | Path-alias stems occupy the file cap before id hits are allowed to fill the rest. | `max_files=1`, `route_ids=["F-001"]` hits `notes/other.md`, stems include `TRADING_SYSTEM_FRAMEWORK`. Routed set is only `notes/other.md`. | High | 93 | Run the stem pass first, same order as `_file_route_from_memory`, and only then admit id files into leftover slots. |
| 2 | src/retrieval/lexical.py:761-770 and 932-960 | Parquet file-route and `_routing_from_parquet` never receive `truth_class_filter` or `include_historical`. They stop at `max_files` or `limit`. Memory applies `_passes_filters` before counting. `search` (480-498) drops failing rows only after the cap is already full. | The cap counts only rows that pass the same filters as the memory path. | `include_historical=False`, `limit=1`. The first `ILIKE` row is `truth_class=HISTORICAL`. The later `CURRENT` row is never stored. `search` then drops the only extra. | High | 94 | Put the filter in the SQL or in `_ingest` before `routed.add` and before the limit check. Pass both flags into the parquet helpers. |
| 3 | src/retrieval/lexical.py:189-190 | For a stem that contains `/`, the first success test is `stem_l in fp`, then `fp.endswith(stem_l)`. A later slash-bounded test never runs once those match. | A slash fragment matches only on path boundaries. | Stem `docs/architecture`, filepath `docs/architecture_notes/readme.md` returns True. Filepath `src/mydocs/architecture` also returns True via `endswith`. | Med | 95 | Keep only the bounded test: `f"/{stem_l.strip('/')}/" in f"/{fp}/"` or `fp == stem` or `fp.endswith("/" + stem)`. |
| 4 | src/retrieval/lexical.py:244-248 | Alias keys match by `key in q_lower`. | Alias keys match on token or phrase boundaries. | Query `confusion about the chart` contains `fusion`, so the stems become `rr_fusion`, `fusion_engine`, and `src/engines`. | Med | 93 | Test aliases with a word-boundary regex, longest phrase first. |
| 5 | src/retrieval/lexical.py:965-978 | Id and route-term predicates are `ILIKE '%' \|\| term \|\| '%'` with no `ESCAPE`. `_` and `%` stay LIKE metacharacters. The stem file-route path is post-filtered by `_stem_as_path_component`; this path is not. Effect under DuckDB is UNVERIFIED (not executed). | The bound pattern is a literal substring. | Term `rr_fusion`. A heading `rrXfusion` satisfies `LIKE '%rr_fusion%'` if `_` is one character. Memory `t in heading` does not. | Med | 80 | Escape `\`, `%`, and `_` before wrapping with `%`, and add `ESCAPE '\'`. |
| 6 | src/retrieval/lexical.py:809-811 and 966 | Each id or term query is `LIMIT 40` or `LIMIT ?` with no `ORDER BY`. Parquet can return an arbitrary 40-row slice. Memory walks every chunk until `limit`. | A path-only match still enters the extra pool when fewer than `limit` accepts exist. | 41 filepaths contain `engine`. The gold file is outside the 40-row slice. `routing_extra_limit` is 120, so memory still returns it and parquet does not. | Med | 86 | Order by a stable key, or filter in SQL to the true component match and raise the cap to `limit`. |
| 7 | src/retrieval/lexical.py:266 and 809 | `extract_file_route_signals` returns `sorted(ids)`, then the parquet id loop keeps only `[:8]`. | Every governed id in the query is eligible until the file cap is actually full. | Ids `F-001` through `F-007`, `CC-A`, and `SEM-031`. Sorted order drops `SEM-031`. | Med | 90 | Drop the hard 8, or cap after path stems have taken their slots, in query order. |

Need to see: DuckDB `LIKE` default escape (finding 5) — UNVERIFIED, not executed. No other callee is unresolved.

High tests (not executed):

```python
def test_parquet_file_route_keeps_path_alias_ahead_of_ids():
    class Con:
        description = [("chunk_id",), ("filepath",), ("ids",)]
        def execute(self, sql, params=None):
            class R:
                def fetchall(_):
                    if "ids ILIKE" in sql:
                        return [("c1", "notes/other.md", "F-001")]
                    return [("c2", "docs/TRADING_SYSTEM_FRAMEWORK.md", "")]
            return R()
    idx._con = Con()
    extra, routed = idx._file_route_from_parquet(
        ["TRADING_SYSTEM_FRAMEWORK"], ["F-001"], max_files=1, per_file=2
    )
    assert any("TRADING_SYSTEM_FRAMEWORK" in k for k in routed)

def test_parquet_routing_limit_skips_filtered_out_rows():
    class Con:
        description = [("chunk_id",), ("truth_class",), ("filepath",), ("ids",), ("symbols",), ("heading",)]
        def execute(self, sql, params=None):
            class R:
                def fetchall(_):
                    if "ids ILIKE" in sql:
                        return [("h", "HISTORICAL", "a.md", "F-001", "", "")]
                    return [("c", "CURRENT", "b.md", "", "", "architecture")]
            return R()
    idx._backend = "parquet"
    idx._con = Con()
    extra = idx._routing_extra_chunks(
        q_terms=["architecture"], q_ids={"F-001"}, q_stems=set(),
        truth_class_filter="CURRENT", include_historical=False,
    )
    assert extra and all(c["truth_class"] == "CURRENT" for c in extra.values())
```

## PACKET C-0171

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/retrieval/monitor.py:140-156 | `record_relevance` writes the event only through `_append_log` (file append, 209-216). `snapshot` averages `recall_at_k` and `mrr` from `self._queries` events whose `event == "relevance"`. `record_query` and `record_query_latency` append to that deque. Relevance never does. | A successful `record_relevance` is visible to the next `snapshot` in the same process. | `record_relevance("q", ["a","b"], ["a"])` returns recall 0.5 and MRR 1.0. `snapshot().recall_at_k` is 0.0 and `mrr` is 0.0. | High | 98 | `self._queries.append(event)` in `record_relevance` before the log append. |
| 2 | src/retrieval/monitor.py:58 and 163-187 | `_indexed_commit` is set once in `__init__`. `record_index` stores `commit_hash` on the index event and does not update `_indexed_commit`. Git failure, timeout, or a non-zero `rev-list` becomes `staleness = 0`. | `embedding_staleness_commits` counts commits after the last successful index, and a git failure is distinct from a fresh index. | Start the process at commit A, index at commit C. Snapshot still shows A's hash and a non-zero rev-list count. If `git` is missing, the count is 0. | Med | 93 | Set `_indexed_commit` from the index event inside `record_index`. On git failure set the snapshot field to a sentinel the caller can see. |
| 3 | src/retrieval/monitor.py:174-188 | The comment says per-domain counts come from the last index event. `per_domain` is always `{}`. `record_index` does not record domains. | `per_domain_chunks` is the domain histogram from the last index, or the field is removed from the snapshot. | Any `snapshot()` after `record_index(10, 100)` returns `per_domain_chunks == {}`. | Med | 96 | Record the histogram on the index event and copy it into the snapshot. |
| 4 | src/retrieval/monitor.py:181 | `total_queries` is `len(self._queries)`. `RetrievalPipeline.retrieve_assembly` (117-124) appends one `query` event and one `latency` event per call. | `total_queries` counts user retrieves once. | One `retrieve_assembly` call makes `snapshot().total_queries == 2`. | Med | 95 | Count events with `event == "query"`, or store latency on the query event. |
| 5 | src/retrieval/monitor.py:150 | `if q.get("latency_s")` drops a stored `0.0` because `0.0` is falsy. | A measured zero latency stays in the average. | One latency event `latency_s=0.0` and one `latency_s=1.0`. The average uses only `1.0`. | Low | 92 | Filter with `q.get("latency_s") is not None`. |
| 6 | src/retrieval/monitor.py:114-115 | An empty `relevant_chunk_ids` returns `{"recall_at_k": 0.0, "mrr": 0.0}` and writes nothing. | Empty ground truth is left unmeasured and is absent from the average. | `relevant_chunk_ids=[]` is indistinguishable, in the return value, from a total miss. | Low | 80 | Return a distinct empty result and skip the average. |

Need to see: none.

High test (not executed):

```python
def test_snapshot_recall_follows_record_relevance(tmp_config):
    monitor = Monitor(tmp_config)
    monitor.record_relevance("q", ["a", "b"], ["a"])
    snap = monitor.snapshot()
    assert snap.recall_at_k == 0.5
    assert snap.mrr == 1.0
```

## PACKET C-0172

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/retrieval/retriever.py:129-139 | Missing `ensure_domains` classes are searched and appended, then the whole list is sorted by score and sliced to `k`. A backfill whose score is below the current top `k` is removed. | Each requested truth class still has one chunk in the assembly after the cut. | `top_k=1`. Main hit is class `A` score 10. Backfill is class `B` score 0.1. The assembly contains only `A`. | High | 93 | Reserve one slot per missing class, then fill the remaining `k - reserved` seats by score. |
| 2 | src/retrieval/retriever.py:134-136 | The backfill calls `search(..., include_historical=True)` and ignores the caller's `include_historical=False`. | The backfill uses the same `include_historical` flag as the main search. | `include_historical=False`, `ensure_domains=["HISTORICAL"]` or a class whose only hit is historical. The backfill still requests historical rows. | Med | 95 | Pass `include_historical=include_historical`. |
| 3 | src/retrieval/retriever.py:126-137 | `min_score` filters the main list only. Backfill hits are appended unfiltered. If the filtered list is shorter than `k`, the low-score backfill stays. | Every chunk in the assembly has `score >= min_score`, including ensured-domain backfill. | `k=5`, `min_score=0.9`, two main hits survive, backfill score is 0.1. The 0.1 hit remains. | Med | 92 | Apply `min_score` to the backfill before append. |
| 4 | src/retrieval/retriever.py:145-149 | After the score cut, the token walk `break`s when the next chunk would exceed `max_tokens`. An ensured chunk sitting last is dropped. | A chunk reserved for `ensure_domains` is kept inside the token budget, or the budget reports that the reservation was dropped. | `k=2`, ensured chunk is rank 2, its text estimate exceeds the remaining budget. `domains_covered` loses that class. | Med | 85 | Apply the token cap per class, or stop only on non-reserved chunks. |
| 5 | src/retrieval/lexical.py:1045-1049 | If `records.parquet` exists, any exception from `_lookup_records_parquet` is swallowed and the method falls through to JSONL, or returns `[]` when JSONL is absent. `retrieve` then returns an assembly with empty `registry_hits`. | A parquet read failure surfaces on the assembly. A missing parquet file is the only path that falls through to JSONL. | Parquet exists and DuckDB raises. JSONL is stale or absent. `registry_hits` is `[]` while chunk retrieval succeeded. | Med | 90 | Catch the narrow IO and import failures, and attach the failure to the assembly instead of `pass`. |
| 6 | src/retrieval/retriever.py:116 | `k = top_k or self.config.top_k_default` treats `0` as missing. | `top_k=0` yields an empty chunk list. | `retrieve("q", top_k=0)` returns `top_k_default` hits. | Low | 96 | Use `k = self.config.top_k_default if top_k is None else top_k`. |

Need to see: none. The packet's unresolved `?.search[4]` is `LexicalIndex.search` at `src/retrieval/lexical.py:426`. It was read.

High test (not executed):

```python
def test_ensure_domains_survives_score_cut(tmp_config):
    class Idx:
        def search(self, query, top_k=None, truth_class_filter=None, include_historical=True):
            if truth_class_filter == "B":
                return [LexHit("b", 0.1, "B")]
            return [LexHit("a", 10.0, "A")]
        def lookup_records(self, query):
            return []
    ctx = Retriever(Idx(), tmp_config).retrieve("q", top_k=1, ensure_domains=["B"])
    assert any(c.truth_class == "B" for c in ctx.chunks)
```

## PACKET C-0173

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/retrieval/vector_store.py:346-353 | `delete_collection` deletes the Chroma collection and sets `_collection = None`. It leaves `_chunk_texts`, `_chunk_metadata`, and `_keyword_index` in place. The next `hybrid_search` passes `_require_keyword_index_loaded` and still ranks the deleted chunks from the keyword and structural legs. | A full delete clears the in-memory keyword maps in the same call. | `add_chunks` + `persist`, then `delete_collection()`. Keyword search still returns the old chunk ids. | High | 95 | After a successful delete, clear `_chunk_texts`, `_chunk_metadata`, and `_keyword_index`. |
| 2 | src/retrieval/vector_store.py:99-101 | If either `chunks` or `embeddings` is empty, the method returns. The length assert runs only when both are non-empty. | A length mismatch, including one empty side, raises. | `chunks=[chunk]`, `embeddings=[]`. Nothing is stored and no error is raised. | Med | 96 | Assert equal lengths first. Return only when both are empty. |
| 3 | src/retrieval/vector_store.py:127-146 | `add_chunks` updates `_chunk_texts` and upserts Chroma. It does not rebuild `_keyword_index`. `persist` does. After one `persist`, a second `add_chunks` leaves the old non-empty index in place, so the guard at 80 does not fire. | Keyword postings include every chunk currently in `_chunk_texts` before the next hybrid search. | Persist batch 1. Add batch 2. `hybrid_search` scores batch 2 in Chroma and omits it from the keyword leg. | Med | 92 | Rebuild the keyword index at the end of `add_chunks`, or make the guard compare a generation counter. |
| 4 | src/retrieval/vector_store.py:371-381 | Any exception from `get_collection` is replaced by `create_collection`. | Only a missing-collection error creates the collection. Other failures propagate. | `get_collection` raises a schema or embedding-function error on an existing collection. `create_collection` then raises "already exists" and the original error is gone. | Med | 78 | Catch the missing-collection exception type only. |
| 5 | src/retrieval/vector_store.py:115 | `filepath` is `str(doc.path.relative_to(repo_root))`. On Windows that uses backslashes. The lexical index writes `as_posix()` paths. | Stored filepaths use forward slashes. | A document under `src/retrieval/lexical.py` is stored as `src\retrieval\lexical.py`. | Low | 85 | Use `relative_to(...).as_posix()`. Windows result was not executed. |

Need to see: none. Chroma's response to duplicate ids inside one `upsert` was not executed.

High test (not executed):

```python
def test_delete_collection_clears_keyword_memory(store):
    store._get_client = lambda: type("C", (), {"delete_collection": lambda *a, **k: None})()
    store._chunk_texts = {"c": "alpha beta gamma"}
    store._chunk_metadata = {"c": {"domain": "CURRENT", "heading": "", "symbols": ""}}
    store._keyword_index = {"alpha": [("c", 1.0)]}
    store.delete_collection()
    assert store._chunk_texts == {}
    assert store._keyword_index == {}
```

## PACKET C-0174

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/retrieval/vector_store.py:259 and 281 | `_structural_boost` reads `self.config.structural_boost`. `_fuse_results` reads `self.config.hybrid_alpha`. `RetrievalConfig` (config.py:78-121) and `build_default_config` define neither field. | Both weights exist on `RetrievalConfig` and are passed into the blend. | `VectorStore(build_default_config())` with a non-empty keyword index. `hybrid_search("alpha")` raises `AttributeError` on `structural_boost`. | High | 96 | Add both fields to `RetrievalConfig` and set them in `build_default_config`. |
| 2 | src/retrieval/vector_store.py:172-183 and 307-315 | Semantic `where` and `_keyword_search` honor `domain_filter`. `_structural_boost` scans every chunk. `_fuse_results` inserts those ids even when semantic and keyword omitted them. | Every returned `SearchResult.domain` equals `domain_filter` when the filter is set. | Filter `CURRENT`. Another domain's heading equals the query and `structural_boost` is positive. That chunk is in the top k. | High | 93 | Pass `domain_filter` into `_structural_boost`, and drop fused ids whose metadata domain disagrees. |
| 3 | src/retrieval/vector_store.py:250-266 | The docstring says exact symbol and heading matches. The test is `heading in query or query in heading`, and the same for each comma-separated symbol, with no minimum length. | A boost fires on an equality match of the heading or of one symbol. | Heading `id`. Query `consider the validation`. `id` is a substring of `consider`, so the chunk is boosted. | Med | 96 | Compare equality on the lowercased heading and on each symbol. |
| 4 | src/retrieval/vector_store.py:224-245 and 320-324 | The keyword leg sums precomputed augmented TF-IDF and divides by query-token count. The class text calls it BM25. The semantic leg stores `1 - j/n` and ignores Chroma distances. `struct` is added outside `alpha`. | The three legs are on one declared scale, and the semantic leg uses the cosine the store docstring names. | One semantic neighbor at rank 0 scores `1.0` whether its cosine is `0.99` or `0.01`. A keyword TF-IDF of `2` plus a struct boost exceeds the `0-1` score described on `SearchResult`. | Med | 88 | Use Chroma distances for the semantic leg, and scale keyword and struct into the same range before the alpha blend. |

Need to see: Chroma `collection.query` when `n_results` is larger than the collection — UNVERIFIED, not executed.

High tests (not executed):

```python
def test_hybrid_search_reads_declared_config(tmp_config, monkeypatch):
    store = VectorStore(tmp_config)
    store._chunk_texts = {"c": "alpha beta gamma"}
    store._keyword_index = {"alpha": [("c", 1.0)]}
    store._chunk_metadata = {"c": {"domain": "CURRENT", "heading": "", "symbols": ""}}
    store._get_collection = lambda: FakeCollection(ids=[["c"]], documents=[["alpha beta gamma"]], metadatas=[[store._chunk_metadata["c"]]])
    monkeypatch.setattr("retrieval.embedding.Embedder.embed", lambda self, q: [0.0])
    results = store.hybrid_search("alpha", top_k=1)
    assert results and results[0].chunk_id == "c"

def test_domain_filter_blocks_structural_only_hits(store):
    store.config.structural_boost = 5.0
    store.config.hybrid_alpha = 0.5
    store._chunk_metadata["other"] = {"domain": "HISTORICAL", "heading": "alpha", "symbols": ""}
    store._chunk_texts["other"] = "alpha"
    results = store.hybrid_search("alpha", top_k=5, domain_filter="CURRENT")
    assert results
    assert all(r.domain == "CURRENT" for r in results)
```

## PACKET C-0212

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/retrieval/lexical.py:534-548 and 564 | `tokenize` keeps repeated tokens (`index_store.py:45-48`). `_bm25_from_memory` adds `idf * tf_norm` once per copy. `_bm25_from_parquet` uniques terms with `dict.fromkeys` first. The module header says the parquet formula is the same formula as the in-memory scorer. `search` passes the same `q_terms` list to whichever backend is loaded. | One query produces the same BM25 score on both backends. | `q_terms=["engine","engine"]`, one posting, `tf=1`, `N=1`, `df=1`, `avgdl=10`, `dl=10`. Memory score is twice the parquet score. | High | 95 | Unique the terms once in `search` before either backend, or apply the same query-tf multiplier in both. |
| 2 | src/retrieval/lexical.py:932-937 | The parquet branch calls `_routing_from_parquet(extra, q_ids, route_terms, limit)` and drops `truth_class_filter` and `include_historical`. The memory branch passes both. `search` filters only after this dict is capped. | Both branches fill `extra` under the same filter. | `truth_class_filter="CURRENT"`, `routing_extra_limit=1`. The first parquet row is `HISTORICAL` and occupies the only slot. | High | 94 | Pass the two flags through and count a row only after `_passes_filters`. |
| 3 | src/utils/duckdb_query.py:319-338 | Cross-view checks compare `run_ids` only among views that have run ids, and `corpus_shas` only among views that have shas. Two attributable views that populate different columns produce one set each, so neither `len(set(...)) > 1` fires. | Attributable views that do not share a run id and do not share a corpus sha raise `LineageConflictError`. | `{"bars": {run_ids:["run-a"], corpus_shas:[], attributable:True}, "features": {run_ids:[], corpus_shas:["deadbeef"], attributable:True}}`. The function returns the report. | Med | 74 | Raise when any attributable view is absent from a dimension that another attributable view populated. |
| 4 | src/utils/duckdb_query.py:303-306 | Internal split uses `len(r["run_ids"]) > 1`, so two copies of one id count as two runs. `read_view_lineage` uses `DISTINCT`, so its own producer avoids this. | Split detection uses the set of ids. | `run_ids=["run-a","run-a"]` raises "MORE THAN ONE run". | Low | 85 | Test `len(set(r["run_ids"])) > 1`. |

Need to see: none. `search` guards `avgdl == 0` with `self._avgdl or 1.0` at line 448, so the BM25 division is safe on that caller. F-064 is a known finding and is outside this flow.

High tests (not executed):

```python
def test_bm25_repeated_term_matches_across_backends(idx, fake_parquet_con):
    idx._chunks = {"c": {"token_count": 10, "truth_class": "CURRENT"}}
    idx._postings = {"engine": [("c", 1)]}
    idx._df = {"engine": 1}
    mem, _ = idx._bm25_from_memory(["engine", "engine"], 1.2, 0.75, 1, 10.0, None, True)
    idx._con = fake_parquet_con  # one posting row (engine, c, 1), df 1, same chunk
    par, _ = idx._bm25_from_parquet(["engine", "engine"], 1.2, 0.75, 1, 10.0, None, True)
    assert mem["c"] == par["c"]

def test_routing_extra_parquet_honors_truth_class(idx, con_historical_then_current):
    idx._backend = "parquet"
    idx._con = con_historical_then_current
    idx.config.routing_extra_limit = 1
    extra = idx._routing_extra_chunks(
        ["architecture"], {"F-001"}, set(), "CURRENT", False
    )
    assert list(extra) == ["current-id"]
```

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
