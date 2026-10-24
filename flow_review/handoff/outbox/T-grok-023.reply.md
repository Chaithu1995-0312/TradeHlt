I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file has six reviews. I'll read the cited source around each suspicious spot and check one prior reply so the format matches.## PACKET C-0163

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/index_store.py:127 | `classify_status` runs once on `doc.content`. Every chunk from `chunker.chunk` receives that same `StatusAssignment`. `classify_status` (src/retrieval/truth_tier.py:254) keeps every demoting marker in the whole text. `NON_LIVE_STATUSES` is `SUPERSEDED`, `RETIRED`, `KILLED`, `FROZEN`, `CONFLICTED` (truth_tier.py:76). Two or more of those yield `CONFLICTED`. `docs/current-findings.md` contains `Status: SUPERSEDED` (line 121), `RETIRED` (line 46), `KILLED` (line 1998), and `FROZEN` (line 1993). The markdown chunker splits on `##` / `###` (chunking.py:183). Pattern trace was not executed. | Each chunk's `lifecycle_status` comes from `classify_status(ch.text)`. A section with no demoting marker stays `LIVE`. | Document `"## Live\nclean paragraph\n\n## Old\nStatus: KILLED\nold row\n"`. The Live chunk row is stored as `KILLED`. On `docs/current-findings.md` the same call stamps every chunk `CONFLICTED`, and `is_non_live` then applies `non_live_penalty`. | High | 92 | Call `classify_status(ch.text)` inside the chunk loop. |
| 2 | src/retrieval/index_store.py:117 | A matching fingerprint increments `skipped` and then falls through. The file is still chunked, posted, and rewritten. `IndexBuildReport.skipped_unchanged` (line 171) reports that count. The comment at lines 119–125 says the v1 contract rewrites every stream. | `skipped_unchanged` counts files whose chunk and posting work was actually omitted. | `rebuild=False` and an unchanged file. The report says `skipped_unchanged=1` while that file's chunks are in `chunks.jsonl`. | Low | 95 | Leave `skipped` at 0 until a branch `continue`s before `classify_status`, or drop the field until delta builds exist. |
| 3 | src/retrieval/index_store.py:295 | `raw_json` is `json.dumps(obj)[:8000]`. The cut can land inside a string. No `src/` reader parses this field (search covered `src/`). | The stored value is valid JSON, or a separate text field carries an explicit truncation marker. | A registry object whose canonical JSON is 8001 characters. `json.loads` on the stored `raw_json` raises `JSONDecodeError`. Not executed. | Low | 93 | Truncate `conclusion` / a text field before `json.dumps`, and store the full dumps when it fits. |

Need to see:
- Packet line numbers in `index_store.py` are five below the source (`build` packet 91 = source 96). Bodies match except `_chunk_to_row`: the packet default `99` is source `_RT["default_authority_rank"]`. `configs/production/v2_htfcrt_2026_08.json` sets that key to `99`.
- `classify_status` on `docs/current-findings.md` was traced from the patterns at truth_tier.py:229–251 and the four lines above. It was not executed.
- `_project_parquet` is a stub in this packet. Its body returns without a status (source 306–319). `build` still writes the manifest and the report. The stale-sidecar effect is filed under C-0164.
- A registry line that is not JSON is skipped (source 263–264) and `records` still counts only the kept rows. SPEC for this module is UNKNOWN, so a hard fail versus a counted skip is a DOCUMENTATION GAP. Not filed.
- `_file_fingerprint` is a `@staticmethod` (source 330). The packet omits the decorator. The call at source 115 is valid.

```python
def test_live_chunk_does_not_inherit_sibling_killed_status(tmp_path, monkeypatch):
    import json
    from retrieval.config import build_default_config
    from retrieval.corpus import Document
    from retrieval.index_store import IndexStore

    cfg = build_default_config()
    cfg.index_dir = tmp_path
    cfg.registry_sources = []
    store = IndexStore(cfg)
    path = tmp_path / "notes.md"
    text = "## Live\n\nclean live paragraph\n\n## Old\n\nStatus: KILLED\nold row\n"
    path.write_text(text, encoding="utf-8")
    doc = Document(
        path=path,
        truth_class="RECORDED",
        authority_rank=1,
        tier_rule="test",
        content=text,
        content_sha="abc",
        metadata={"filepath": "notes.md"},
    )
    monkeypatch.setattr(store.corpus, "discover", lambda: [doc])
    store.build(rebuild=True)
    rows = [
        json.loads(line)
        for line in (tmp_path / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    live = next(r for r in rows if r["heading"] == "Live")
    assert live["lifecycle_status"] == "LIVE"
```

UNVERIFIED: pytest was not run.

## PACKET C-0164

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/index_store.py:307 | A missing or zero-byte JSONL returns immediately. Any exception from `compact_jsonl`, including `ValueError` when `_build_plan` returns an empty plan (parquet_store.py:473), is swallowed at lines 315–319. An existing `*.parquet` beside that JSONL is left in place. `compact_jsonl` only calls `_rmtree` after a non-empty plan, so the empty and unparseable paths never remove the sidecar. `IndexStore` describes those sidecars as NEVER-STALE (index_store.py:4–5). | An empty or unreadable JSONL removes the matching sidecar and manifest. A failed `compact_jsonl` removes a half-written sidecar or raises. | `chunks.jsonl` is `""` or `"not-json\n"`, and `chunks.parquet` already holds bytes `OLD`. After `_project_parquet`, `chunks.parquet` still holds `OLD`. `LexicalIndex.load` (lexical.py:333) queries that file whenever the path exists. | High | 90 | On the empty and exception paths, delete `projection_path(src)` and `manifest_path(src)`. Surface the compact error on the build report. |
| 2 | src/retrieval/index_store.py:316 | The retrieval caller always passes `verify=False`. `compact_jsonl` writes the manifest before the optional second write that records `verified` (parquet_store.py:520–523). A finished projection and a projection that never ran the check leave the same kind of manifest. | The retrieval build runs `verify=True`, or the build report states that the sidecar is unchecked. | A projection whose encoded rows differ from the JSONL still returns from `_project_parquet` with no error. The manifest has no `verified` key. Round-trip was not executed. | Med | 78 | Call `compact_jsonl(src, verify=True)` and fail the build when `manifest["verified"]` is false. |

Need to see:
- Packet `_project_parquet` lines are five below the source (packet 301 = source 306). `parquet_store.py` line numbers in the packet match the source.
- `observe` (parquet_store.py:180) classifies `bool` before `int` and rejects `bool` inside numeric lists. The unresolved `?.observe` edge is that method. Mixed top-level int+float stays `_JSON` (line 220).
- `_encode_scalar` (parquet_store.py:335) stores a non-finite float as `None`. That callee is outside this packet. Retrieval chunk rows are strings and ints, so this was not filed against the retrieval caller.
- Whether DuckDB on Windows keeps a replaced parquet open was not executed.

```python
def test_empty_jsonl_projection_drops_stale_parquet(tmp_path):
    from retrieval.config import build_default_config
    from retrieval.index_store import IndexStore

    cfg = build_default_config()
    cfg.index_dir = tmp_path
    store = IndexStore(cfg)
    src = tmp_path / "chunks.jsonl"
    src.write_text("", encoding="utf-8")
    stale = src.with_suffix(".parquet")
    stale.write_bytes(b"OLD")
    store._project_parquet(src)
    assert not stale.exists()
```

UNVERIFIED: pytest was not run. `IndexStore` construction was not executed.

## PACKET C-0165

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/lexical.py:1098 | After the exact `rid in q_ids` test, any non-empty id matches when `rid.lower()` is a substring of the whole query. `lookup_records` stops at `limit` in file order (lexical.py:1063). The docstring at line 1039 calls this exact-id or substring lookup. | A substring hit requires an identifier boundary, so a shorter id does not match inside a longer id. `limit` fills with boundary matches. | Records in order `{"id": "findings.jsonl:1"}`, `{"id": "F-016"}`. `_record_matches({"id": "findings.jsonl:1"}, {"F-016"}, "see findings.jsonl:12")` is true. `lookup_records("see findings.jsonl:12", limit=1)` returns the `:1` row. Not executed. | Med | 88 | Match with a left and right boundary around the escaped id. Prefer an exact `q_ids` hit over a shorter substring hit when applying `limit`. |

Need to see:
- Packet lines are five below the source (`_as_float` packet 80 = source 85, `_record_matches` packet 1089 = source 1094).
- The call-graph edge `_as_float -> _record_matches` is not in the source. `_record_matches` calls `_as_str`. `_as_float` has no caller under `src/` (search). `float("nan")` returns `nan` from `_as_float` (the `float()` call succeeds). Unreachable, so not filed.
- Registry ids produced by `_load_registry_records` include governed ids and the fallback `f"{path.name}:{i}"` (index_store.py:272).

No High issues.

## PACKET C-0166

no findings

Need to see:
- KNOWN F-064 is a feature-scale finding. It is not re-reported.
- Packet `_load_parquet` lines are five below the source (packet 362 = source 367). `duckdb_query.py` line numbers in the packet match the source.
- `check_lineage_conflicts` (duckdb_query.py:319–353) raises when one view has multiple run ids or corpus hashes, or when two attributable views disagree. A view with neither column stays `attributable: False` and passes. Retrieval chunk rows from `_chunk_to_row` have no `run_id` or `corpus_sha256`. This pass was read, not executed in DuckDB.
- `_sql_quote` doubles single quotes (duckdb_query.py:96). View names must match `^[A-Za-z_][A-Za-z0-9_]*$` (line 88). `chunks` and `postings` pass that pattern.
- A sidecar whose schema has no `token_count` column was not executed. The AVG query names that column. Current `_chunk_to_row` always writes `token_count`.
- F-064 is the only KNOWN item on this packet.

No High issues.

## PACKET C-0167

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/lexical.py:333 | `load` opens the Parquet backend whenever both sidecar paths exist, then returns. It does not call `projection_status`. A read error inside `_load_parquet` is not caught, so the JSONL branch at line 344 is unreachable while those paths exist. The module docstring (lexical.py:4–7) says the query path reads the sidecars. `projection_status` (parquet_store.py:121) already returns `STALE` when size or mtime differs from the manifest. | A `STALE` or unreadable sidecar is removed or skipped. A JSONL pair under `_JSONL_FALLBACK_MAX_BYTES` (2_000_000, lexical.py:40) loads when the sidecar is absent or stale. | `chunks.jsonl` and `postings.jsonl` hold one new chunk. `chunks.parquet` and `postings.parquet` still exist from an older build (`_project_parquet` left them, C-0164). `load` serves the old sidecar. The same paths filled with `b"NOT_A_PARQUET"` raise in `_load_parquet` instead of using the JSONL fixture. Not executed. | High | 88 | Call `projection_status` on both JSONL sources. On `STALE`, `ABSENT`, or a read error, close the connection and take the JSONL branch when it is under the cap. |
| 2 | src/retrieval/lexical.py:444 | `k = top_k or self.config.top_k_default`. `top_k_default` is 10 (config.py:169). `top_k=0` becomes 10. `top_k=-1` stays `-1`. `hits[:k]` at line 520 then drops the last hit. `candidate_n = max(candidate_n, k)` treats `-1` as smaller than 600. | `top_k=0` returns an empty list. A negative `top_k` raises `ValueError`. A positive `top_k` returns that many hits. | `search("crt", top_k=0)` returns 10 hits. `search("crt", top_k=-1)` returns every pooled hit except the last. Not executed. | Med | 94 | Use `self.config.top_k_default` only when `top_k is None`. Reject `top_k < 0`. |

Need to see:
- Packet lines are five below the source (`search` packet 421 = source 426, `load` packet 316 = source 321).
- `_close` (lexical.py:314) swallows every exception from `con.close()`. A Windows lock left by a failed close was not executed.
- Equal scores keep set-iteration order of `pool` (line 502) because `hits.sort` is stable. Cross-process tie order was not executed.
- Whether an already-open DuckDB view sees a replaced parquet file was not executed.

```python
def test_load_uses_jsonl_when_sidecar_is_unreadable(tmp_path):
    from retrieval.config import build_default_config
    from retrieval.lexical import LexicalIndex

    cfg = build_default_config()
    cfg.index_dir = tmp_path
    idx = LexicalIndex(cfg)
    (tmp_path / "chunks.jsonl").write_text(
        '{"chunk_id":"c1","text":"alpha bravo","token_count":2,'
        '"filepath":"a.md","truth_class":"CURRENT","lifecycle_status":"LIVE"}\n',
        encoding="utf-8",
    )
    (tmp_path / "postings.jsonl").write_text(
        '{"term":"alpha","chunk_id":"c1","tf":1}\n',
        encoding="utf-8",
    )
    (tmp_path / "chunks.parquet").write_bytes(b"NOT_A_PARQUET")
    (tmp_path / "postings.parquet").write_bytes(b"NOT_A_PARQUET")
    idx.load()
    assert idx._backend == "jsonl"
    assert "c1" in idx._chunks
```

UNVERIFIED: pytest was not run.

## PACKET C-0168

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/lexical.py:881 | The id loop appends filepath keys with no `_passes_filters` call. The stem loop above it filters (line 869). `routed = set(matched_fps[:max_files])` then keeps that prefix. The chunk loop filters again (line 889), so a file that was only a slot filler contributes no chunks and still occupies the cap. | Every file added to `matched_fps` has already passed `truth_class_filter` and `include_historical`. | `max_files=1`, `include_historical=False`. Dict order is a HISTORICAL chunk with `ids="F-016"`, then a CURRENT chunk with `ids="F-016"`. `route_ids=["F-016"]`. `routed` is the historical path. The CURRENT file receives no `file_route_boost`. | Med | 90 | Run `_passes_filters` in the id loop before `matched_fps.append`. Apply `max_files` there too. |
| 2 | src/retrieval/lexical.py:657 | A symbol matches when `sym in q_lower`, when the entire query is a substring of `sym` (`q_lower in sym`), or when `sym in stems`. `symbol_boost` is 2.5 (config.py:173). The third clause is a token match. The second clause fires for any query that sits inside the symbol name. | The symbol boost requires the symbol as a token or as a whole string inside the query. | Chunk `symbols="UltronRiskGate"`, query `"gate"`. `"gate" in "ultronriskgate"` is true, so the chunk gains 2.5. Not executed. | Med | 92 | Drop `q_lower in sym`. Keep `sym in q_lower` for a full-symbol mention and `sym in stems` for a token. |
| 3 | src/retrieval/lexical.py:644 | `non_live_penalty` (0.35, config.py:183) multiplies BM25 only. `exact_id_boost` (4.0) and `symbol_boost` (2.5) are added after that multiply (lines 651–675). The config docstring says the penalty demotes `KILLED` / `RETIRED` / `SUPERSEDED` / `FROZEN` / `CONFLICTED` chunks. The later json and short-chunk multipliers do cover the boosts. | The non-live multiplier applies to the score after the additive boosts. | `lifecycle_status="KILLED"`, `bm25=0`, `symbols="gate"`, query `"gate"`. Score becomes 2.5 before rank decay. A LIVE chunk with `bm25=2.0` and no symbol stays near 2.0 and ranks below the KILLED chunk. Not executed. | Med | 84 | Apply `non_live_penalty` after the id, symbol, heading, stem, and file-route boosts. |
| 4 | src/retrieval/lexical.py:884 | `gid in ids_raw` is a raw substring of the comma-joined id string. `extract_file_route_signals` (lexical.py:264) feeds governed ids, including variable-length `CC-*` / `MC-*` ids. | An id hit is a comma-separated token, with the same boundary rule as `_record_matches`. | `route_ids=["CC-FINDING"]`, chunk `ids="CC-FINDING-EXPORT"`. The file is routed. Not executed. | Low | 80 | Split `ids` on commas and test set membership. |

Need to see:
- Packet lines are five below the source (`_finish_hit` packet 622 = source 627, `_file_route_from_memory` packet 847 = source 852, `_is_json_record_noise` packet 106 = source 111, `_apply_file_aggregation` packet 1008 = source 1013).
- Packet literals `1.0`, `99`, `0.03`, `0.15`, and `96` are source reads of `retrieval_params`. On `v2_htfcrt_2026_08` those values are `default_truth_class_weight=1.0`, `default_authority_rank=99`, `rank_decay=0.03`, `local_boost=0.15`, `json_snippet_max_chars=96`. Same behavior.
- The memory route keeps the first `per_file` chunks in `_chunks` insertion order (line 899). SPEC is UNKNOWN for whether that order should be BM25 order. Not filed.
- `_passes_filters` (lexical.py:615) treats a falsy `truth_class_filter` as no class filter and drops `HISTORICAL` only when `include_historical` is false. Default `include_historical` on `search` is true.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
