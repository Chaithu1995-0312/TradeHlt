I'll read the handoff and follow it with file reads and search only. No edits and no commands.The packet file has six reviews. I'll read the functions and their callers so findings stay tied to the code.## PACKET C-0074

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/bitnet/zone_cosine_searcher.py:264 | List-form `mu` sets `n`. `sigma` and `weights` are converted independently. The loop at line 282 indexes all three at `i`. A shorter `sigma` or `weights` list raises `IndexError`. The docstring says the function returns a float in `[0, 1]`. `BitNetZoneGate.check` (read at `live_engine.py:397`) catches that and drops the zone. | Unequal list lengths return a defined score or a `ValueError` that names the field. A short `sigma` does not raise `IndexError` out of a float-returning scorer. | `compute_gaussian_score([0.0, 0.0], {"mu": [0.0, 0.0], "sigma": [1.0], "weights": [1.0, 1.0]})` raises `IndexError` on `sigma_list[1]`. | Med | 93 | Require `len(mu) == len(sigma) == len(weights)` before the loop. Raise `ValueError` with the three lengths. |
| 2 | src/bitnet/zone_cosine_searcher.py:253 | A missing `sigma` or `weights` key becomes `[]`. The dict branch then calls `.get` on that list. The per-key defaults `1e-9` and `1.0` on lines 260–261 run only when those objects are already dicts. | A dict-form zone with `mu` and a missing `sigma` uses sigma `1e-9` per key. A missing `weights` dict uses weight `1.0` per key, which is what the inline comment describes. | `{"mu": {"a": 0.0}, "weights": {"a": 1.0}}` raises `AttributeError: 'list' object has no attribute 'get'`. | Med | 95 | Default missing `sigma` and `weights` to `{}` when `mu` is a dict. |
| 3 | src/bitnet/zone_cosine_searcher.py:83 | `to_dict` returns the live `mu`, `sigma`, `weights`, and `meta` objects. A later write to the returned dict changes the candidate. `from_dict` copies only when it builds a new instance. | A serialised dict is a snapshot. Editing it leaves the original candidate unchanged, and `from_dict` rebuilds from that snapshot. | `d = candidate.to_dict(); d["mu"]["a"] = 99` makes `candidate.mu["a"] == 99`. | Low | 90 | Return `dict(self.mu)`, `dict(self.sigma)`, `dict(self.weights)`, and `dict(self.meta)`. |
| 4 | src/bitnet/zone_cosine_searcher.py:154 | `to_registry_dict` stores `feature_keys` in `mu` key order. `compute_gaussian_score` never reads `feature_keys`. Scoring uses `features[:n]` (line 273). `models/zone_registry.json` and `models/zone_registry_v4_2026_07.json` have no `feature_keys` field (searched). Both files' `feature_order` is 38 names and zone `mu` is 38 numbers (lines read). | When `feature_keys` is present, the score aligns each `mu` element to that name. A list with no `feature_keys` stays positional. | A zone whose `feature_keys` are `["b", "a"]` and whose `mu` is `[10.0, 0.0]`, scored with the vector `[0.0, 10.0]`, treats `0.0` as the mean of `b`. | Low | 84 | In the list branch, if `feature_keys` is present, score by name against a caller-supplied order, and reject a length mismatch. |

Need to see:
- Packet `from_dict` shows `d.get("threshold", 0.7)`. Source line 98 uses `_BT["zone_default_threshold"]`. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`. That file's `bitnet_tooling.zone_default_threshold` is `0.7` (line 331). Same value. The runtime `_tunables` lookup was not executed.
- `tests/test_zone_gate.py:120` pins a short feature vector to score `0.0`, and line 125 pins trailing extra elements as ignored. Those branches match the tests, so they are not filed here.
- `load_zone_registry` (source line 384) returns `data.get("zones", [])` with no type check. The current registries' `zones` value is a list (file read). A non-list `zones` was not executed through `BitNetZoneGate`.
- `ZoneResult`'s docstring says `BitNetSearchEngine.run_search()` produces it. That method is absent on the class (see C-0075).
- `ZoneResult.__repr__` (line 168) formats `avg_rr` and `winrate` with `.3f` / `.2f`. A `None` metric raises `TypeError`. Debug-only (`pragma: no cover`). Not scored.

No High issues.

## PACKET C-0075

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/bitnet/zone_cosine_searcher.py:402 | `__init__` takes `index_path` and loads a JSON list. The class has `_load_index`, `search`, and `search_by_vector`. It has no `run_search` and no `save_zones`. The package entry at `src/bitnet/__init__.py:25` constructs `BitNetSearchEngine(X, y_rr, y_win)` and calls `run_search` then `save_zones`. The same file's `ZoneResult` docstring (line 117) names `run_search` as the producer. | The published constructor accepts the dataset triple and `run_search` returns zones that `save_zones` can write. A path-index loader stays a separate type. | `BitNetSearchEngine([[0.0]], [0.1], [1])` hits `os.path.exists` with a list (`TypeError`). A real path then fails on `engine.run_search` with `AttributeError`. | High | 94 | Restore `run_search` / `save_zones` on this class, or point the package quick start at the class that owns that job. |
| 2 | src/bitnet/zone_cosine_searcher.py:475 | `search` and `search_by_vector` (line 504) return `results[:top_k]`. A negative `top_k` is a Python tail slice. `top_k=0` returns an empty list, which matches "return zero hits". | `top_k <= 0` returns an empty list. A positive `top_k` returns that many nearest rows. | An index of three equal-length vectors and `search_by_vector(vec, top_k=-1)` returns two rows. | Low | 92 | If `top_k <= 0`, return `[]` before the slice. |
| 3 | src/bitnet/zone_cosine_searcher.py:410 | `_load_index` opens the index with `open(path, "r")` and no encoding. `load_zone_registry` in the same file opens UTF-8. On this Windows host the default text encoding is the ANSI code page. | The index file is read as UTF-8, same as the zone registry loader. | An index entry label containing `café` stored as UTF-8 raises `UnicodeDecodeError` under cp1252. Not executed. | Low | 74 | `open(self.index_path, "r", encoding="utf-8")`. |

Need to see:
- Packet line numbers for this class are five lines above the source (`_load_index` is source line 407). The bodies match. Citations above are the source lines.
- `extract_feature_vector` (read) builds `CANONICAL_FEATURE_ORDER` and `CANONICAL_FEATURE_DIM` is 79 (`feature_schema.py:169`). The load check rejects any other stored length. That part holds.
- `cosine_similarity` zero-pads via `zip` while magnitudes use the full lists. Both `search` and a successful `_load_index` require equal `CANONICAL_FEATURE_DIM` lengths, so the public search path does not hit the unequal case.
- No repo caller constructs `BitNetSearchEngine` (search). The break is the published entry point.

```python
def test_bitnet_search_engine_matches_package_entry():
    from bitnet.zone_cosine_searcher import BitNetSearchEngine
    assert hasattr(BitNetSearchEngine, "run_search")
    assert hasattr(BitNetSearchEngine, "save_zones")
    # (X, y_rr, y_win) is the constructor src/bitnet/__init__.py publishes.
    BitNetSearchEngine([[0.0]], [0.0], [0])
```

UNVERIFIED: pytest was not run.

## PACKET C-0076

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/bitnet/zone_validator.py:59 | Each gate is a raw comparison. `float("nan") < 100`, `nan <= 0.30`, `nan > 0.25`, and `nan < 0.40` are all false, so every check falls through. `check` returns `(True, "accepted")`. The module docstring says this is the guard that keeps weak zones out of the registry. | A non-finite `trade_count`, `avg_rr`, `max_drawdown`, or `winrate` is rejected with an explicit reason. | `ZoneValidator.check({"trade_count": 150, "avg_rr": float("nan"), "max_drawdown": 0.1, "winrate": 0.55})` returns `(True, "accepted")`. Comparison not executed in this session. | High | 95 | Reject when any metric fails `math.isfinite`. Do that before the four thresholds. |
| 2 | src/bitnet/zone_validator.py:62 | `avg_rr <= MIN_AVG_RR` rejects the boundary. `trade_count` uses `<`, `max_drawdown` uses `>`, and `winrate` uses `<`, so those three boundaries pass. The class comment calls `MIN_AVG_RR` the minimum required (0.30). | `avg_rr == MIN_AVG_RR` is accepted, same boundary rule as `MIN_TRADES` and `MIN_WINRATE`. | `{"trade_count": 100, "avg_rr": 0.30, "max_drawdown": 0.25, "winrate": 0.40}` returns `(False, "low_avg_rr ...")`. | Low | 76 | Compare with `<` so the stated minimum passes. |
| 3 | src/bitnet/zone_validator.py:82 | `with_thresholds` default arguments are the literals 100, 0.30, 0.25, 0.40. They are not read from `cls.MIN_*`. A later assignment to `ZoneValidator.MIN_TRADES` is ignored by a no-argument `with_thresholds()` call. | A no-argument factory copies the class thresholds it is invoked on. | After `ZoneValidator.MIN_TRADES = 500`, `ZoneValidator.with_thresholds().MIN_TRADES` is 100. | Low | 88 | Default each argument to `None` and fill from `cls.MIN_TRADES`, `cls.MIN_AVG_RR`, `cls.MAX_DRAWDOWN`, and `cls.MIN_WINRATE`. |

Need to see:
- Missing keys are fail-closed: absent `trade_count` becomes 0, absent `avg_rr` and `winrate` become 0.0, absent `max_drawdown` becomes 1.0 (source comment on line 56). That matches the guard.
- In-repo callers of `ZoneValidator.check` are the class docstring and `src/bitnet/_smoke_test.py`. `_evaluate_subset` emits a fraction win rate (read). A percent-valued `winrate` was not found on a caller.
- `None` or a string metric raises `TypeError` on the comparison. That path fails loud. Not scored.

```python
def test_zone_validator_rejects_nan_expectancy():
    from bitnet.zone_validator import ZoneValidator
    ok, reason = ZoneValidator.check({
        "trade_count": 150,
        "avg_rr": float("nan"),
        "max_drawdown": 0.1,
        "winrate": 0.55,
    })
    assert ok is False, reason
```

UNVERIFIED: pytest was not run.

## PACKET C-0152

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/index_store.py:307 | `build` rewrites `chunks.jsonl` and `postings.jsonl`, then `_project_parquet` returns immediately when the JSONL is missing or zero bytes, and on any projection exception (line 317). It leaves an existing `.parquet` in place. `LexicalIndex.load` (read at `lexical.py:331`) uses the parquet sidecars whenever both files exist and does not read the new JSONL. `RetrievalPipeline.index` then sets `lexical._loaded = False` (line 95), so the next query loads those sidecars. | After `index()` returns, the next query reads the rows just written. An empty rebuild removes the previous sidecars. A failed projection removes them or surfaces the error. | `chunks.parquet` and `postings.parquet` hold an older corpus. `index(rebuild=True)` writes an empty chunk stream and returns `0`. The next `retrieve` still serves the old parquet hits. Projection failure path not executed. | High | 88 | On a zero-byte JSONL, delete the matching parquet. If `compact_jsonl` fails, delete the sidecar or raise. `load` falls back to JSONL when the sidecar is older than the JSONL. |
| 2 | src/retrieval/monitor.py:64 | `record_index` stores `commit_hash` on the event and appends it. `self._indexed_commit` is set only in `Monitor.__init__` (line 58). `snapshot` (line 165) counts `git rev-list {_indexed_commit}..HEAD` from that initial value. | A successful `index()` moves the staleness baseline to the commit just recorded. `embedding_staleness_commits` is 0 when HEAD is that commit. | Process starts at commit A. A new commit B is made and `index()` runs. `snapshot().embedding_staleness_commits` stays 1. Git output not executed. | Med | 86 | In `record_index`, set `self._indexed_commit` to the commit just read. |

Need to see:
- `IndexStore.build` (read) returns `IndexBuildReport.docs` and `.chunks` as ints. `record_index(report.docs, report.chunks)` matches that shape. The unresolved `?.build` edge is this method.
- `build` still chunks files whose fingerprint matches (the `skipped += 1` branch falls through). `index()` returns the full chunk count. SPEC for this flow is UNKNOWN. The count matches the rows written, so this is not filed as a defect.
- Whether an open DuckDB connection blocks the parquet replace on Windows was not executed.
- F-054 is a feature-DAG finding. It is not re-reported.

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

## PACKET C-0153

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/__init__.py:104 | `retrieve` forwards `top_k` to `Retriever.retrieve`. That callee sets `k = top_k or self.config.top_k_default` (`retriever.py:116`). `LexicalIndex.search` does the same (`lexical.py:444`) and returns `hits[:k]` (`lexical.py:520`). `top_k_default` is 10 (`config.py:169`). `top_k=0` is replaced by 10. `top_k=-1` stays `-1`, and both slices drop a tail element. | `top_k=0` returns an empty list. `top_k=-1` raises `ValueError`. A positive `top_k` returns that many hits. | `pipeline.retrieve("crt", top_k=0)` returns 10 hits. `pipeline.retrieve("crt", top_k=-1)` drops two tail hits (lexical slice, then retriever slice). Not executed. | Med | 94 | Treat only `None` as "use the default". Reject `top_k < 0`. Pass `0` through both layers. |

Need to see:
- The packet's caller edge says `scripts.rag_index:cmd_metrics`. Source `scripts/rag_index.py:80` calls `pipe.metrics()`, which returns `monitor.snapshot()`. It does not call `retrieve`.
- `domain_filter` is passed through as `truth_class_filter`. `LexicalIndex._passes_filters` (line 621) keeps a hit only when `truth_class` equals that string. `HybridResult.domain` is documented as the truth-class alias. An empty string is falsy, so the filter is skipped. SPEC is UNKNOWN, so the alias is a DOCUMENTATION GAP only if a caller uses path domains. No such caller was required to judge the `top_k` bug.
- `retrieve` returns `ctx.chunks` and the return annotation is `list[HybridResult]`. Divergence flags stay on `ContextAssembly`, which `retrieve_assembly` returns. That split matches the two method signatures.

No High issues.

## PACKET C-0154

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/chunking.py:355 | Every sub-chunk copies the parent `start_line` and `end_line` (also lines 373–374). `Chunk.__len__` is `len(text)`. `IndexStore._chunk_to_row` stores those line fields (read at `index_store.py:223`). | Each sub-chunk's line range covers only the paragraphs in that sub-chunk. | Parent lines 10–20, text `"AAAA\n\nBBBB"`, `chunk_max_chars=4`. Both emitted sub-chunks report `start_line=10` and `end_line=20`. | Med | 92 | Track a running line offset from `chunk.start_line` and set each sub-chunk's end from the lines it consumed. |
| 2 | src/retrieval/chunking.py:347 | `para_len = len(para) + 2` adds a separator for every paragraph, including the last. The joined length is `sum(len(p)) + 2 * (n - 1)`, so the counter is two characters high. The flush uses that counter. | The flush decision uses `len("\n\n".join(current + [para]))`. A pair whose joined text is within `chunk_max_chars` stays one chunk. | `chunk_max_chars=10`, paragraphs `"12345"` and `"678"`. Joined text is `"12345\n\n678"` (length 10). The counter sees 12 and emits two chunks. | Low | 90 | Compare against the length of the joined candidate, and drop the extra `+ 2` on the last paragraph. |

Need to see:
- `RetrievalConfig.chunk_max_chars` is documented as a soft cap (`config.py:55`). A single paragraph longer than the cap is emitted whole because the flush requires `current` to be non-empty. That matches the soft cap, so it is not filed as a defect.
- SPEC for this flow is UNKNOWN. The line fields are judged from the `Chunk` docstring in the same file (lines 36–37): start and end are the chunk's own location in the document.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
