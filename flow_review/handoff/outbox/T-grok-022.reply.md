I'll read the handoff and follow it exactly, using only file reads and search.The packet file has six reviews. I'll read the functions the packets leave out so line-level claims stay tied to the source.## PACKET C-0155

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/retrieval/chunking.py:121` and `:162` | The gap before the first class/function is kept only while `prev_end == 1`. Later module-level lines are not emitted. The tail runs only after the last node's `end_lineno`. Statements between two top-level defs are in neither chunk. | Every source line should land in some chunk. Module-level statements between constructs need their own span. | `def alpha():\n    return 1\n\nKEEP_ME = "lost"\n\ndef beta():\n    return 2\n` — `KEEP_ME` is absent from every chunk text. | High | 96 | While walking top-level statements, emit the uncovered range whenever `start > prev_end`, not only when `prev_end == 1`. Track `prev_end` as a high-water mark. |
| 2 | `src/retrieval/chunking.py:107-111` and `:162` | `ast.walk` collects nested defs, then sorts by start line. A method is visited after its class and sets `prev_end = method.end_lineno + 1`, which moves the cursor backward. The tail then re-ingests the rest of the class and labels it `<module-tail>`. | Nested defs must not rewind coverage. The tail should be only lines after the last top-level construct. | `class Foo:\n    def bar(self):\n        return 1\n    x = 2\nAFTER = 1` — tail text includes `x = 2` and is headed `<module-tail>`. | Med | 94 | Iterate `tree.body` only (recurse for chunk emission if nested chunks are wanted). Update `prev_end` with `max`. |
| 3 | `src/retrieval/chunking.py:314-333`; `config.py:56` and `:168` | `_chunk_with_overlap` splits on blank lines and advances `start_line` by `end_line + 2`. `chunk_overlap_chars` (default 200) is never read. The module and function docstrings say fallback chunks overlap. | Adjacent fallback chunks should share `chunk_overlap_chars` of text, or the config field and docstrings should be removed if overlap is not part of the contract. | Any two paragraphs. The next chunk starts after the blank line with zero shared characters. A gap of two blank lines also shifts later `start_line` values up by the extra blanks (`"a\n\n\nb"` cites `b` at line 3; it is line 4). | Med | 97 | Apply `chunk_overlap_chars` on the text boundary, and count separator lines from the split match instead of assuming one blank line. |
| 4 | `src/retrieval/chunking.py:191` | A line matching `^(#{2,3})\s+` always starts a section, including inside a fenced code block. | Heading splits should apply to ATX headings in document prose. A fence should be opaque until its closer. | `"## Real\n\n```\n## not a heading\n```\n"` becomes two chunks; the second heading is `not a heading`. | Med | 92 | Track a fence toggle and ignore heading matches while it is open. |
| 5 | `src/retrieval/chunking.py:295` | A JSON/JSONL line longer than `chunk_max_chars` is sliced to that length. The tail is discarded. `chunk()` then sees a short chunk and does not call `_split_oversized`. | Oversized text should be split, not dropped. `chunk()` already states that contract. | One 2001-character JSONL line with default `chunk_max_chars` 1500. Characters 1501–2001 are in no chunk. | Med | 94 | Keep the full line and let `_split_oversized` split it, or emit continued chunks that cover the tail. |
| 6 | `src/retrieval/chunking.py:289` | After the exact `registry_sources` check, any `.jsonl` path whose string ends with a registry filename is returned as `[]`. `endswith(Path(name))` is a suffix test, not a filename test. | Skip the configured registry paths (and, if intended, paths whose filename is exactly that name). Do not skip a different filename that merely ends with the registry name. | `registry_sources` contains `data/findings.jsonl`. `notes/old_findings.jsonl` matches `endswith("findings.jsonl")` and is indexed as nothing. | Med | 95 | Compare `Path(rel).name == Path(r).name`, or only the exact relative path. |
| 7 | `src/retrieval/chunking.py:346-364` | `_split_oversized` flushes only when `current` is already non-empty. One paragraph longer than the cap is returned whole. Every sub-chunk copies the parent `start_line`/`end_line`. | Each returned piece should be within `chunk_max_chars`, and its line span should be the lines that piece came from. | A single 5000-character paragraph with no blank line. `chunk()` returns one chunk of length 5000. A multi-paragraph split cites every piece with the original full span. | Med | 93 | Hard-split an over-long paragraph, and recompute line bounds from the emitted text. |
| 8 | `src/retrieval/chunking.py:121-132` versus `:277-306` | Lines before the first def are stored under heading `module-docstring` even when they are imports. `_chunk_json` line-splits `.json` as well as `.jsonl`, while the module header says JSON splits on top-level keys. | Imports should not be labeled as the module docstring. Whether pretty-printed JSON is per-line or per top-level key is unspecified (SPEC UNKNOWN). | `"import os\n\ndef f():\n    pass\n"` yields a chunk headed `module-docstring` whose text is `import os`. A two-line `configs/**/*.json` object becomes two `json-record` chunks. | Low | 84 | Label the leading span `module-preamble`. Treat the JSON object split as a DOCUMENTATION GAP until a contract picks key boundaries or per-line records. |

Need to see: none. `Chunk.__len__` is `len(text)` (`chunking.py:50-51`). Packet excerpts match these functions except where noted above; `_split_oversized` was read because `chunk()` calls it.

High test (fails on current code):

```python
def test_inter_function_module_statement_is_chunked():
    from pathlib import Path
    from retrieval.chunking import Chunker
    from retrieval.config import build_default_config
    from retrieval.corpus import Document
    src = "def alpha():\n    return 1\n\nKEEP_ME = 'lost'\n\ndef beta():\n    return 2\n"
    doc = Document(
        path=Path("sample.py"), truth_class="CURRENT", authority_rank=0,
        tier_rule="test", content=src,
    )
    texts = "\n".join(c.text for c in Chunker(build_default_config()).chunk(doc))
    assert "KEEP_ME" in texts
```

## PACKET C-0156

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/retrieval/claude_integration.py:46-53` | `get_context` accepts `ensure_domains` and does not pass it. `RetrievalPipeline.retrieve_assembly` has no such parameter. `Retriever.retrieve` implements it (`retriever.py:112-139`) and is never reached with that argument. | A non-empty `ensure_domains` list should be forwarded into `Retriever.retrieve`, which already fetches a missing truth class. | `get_context("risk gate", ensure_domains=["CURRENT"])` returns the ordinary top-k assembly with no extra CURRENT hit. | Med | 97 | Add `ensure_domains` to `retrieve_assembly` and pass `ensure_domains=ensure_domains`. |
| 2 | `src/retrieval/retriever.py:242` and `:253` | The compact body always prints `ctx.chunks[:5]`. The "and N more" line uses `_RT["display_chunks"]` (5 on `v2_htfcrt_2026_08`). The packet excerpt shows a literal 5 in both places; the source footer does not. | The printed count and the remainder should use the same cap. | `display_chunks=2` with 4 chunks prints 4 lines and `… and 2 more`. `display_chunks=8` with 10 chunks prints 5 lines and `… and 2 more`. | Med | 93 | Enumerate `ctx.chunks[:_RT["display_chunks"]]`. |
| 3 | `src/retrieval/claude_integration.py:50`; `retriever.py:116` and `:147` | `top_k or default` replaces `0` with `top_k_default`. `if max_tokens and ...` treats `max_tokens=0` as unlimited. | `0` should mean zero hits or zero tokens if those values are legal inputs; otherwise the signature should reject them. | `get_formatted_context("q", top_k=0)` retrieves the default 10. `get_formatted_context("q", max_tokens=0)` does not stop at zero tokens. | Low | 90 | Use `if top_k is None` and `if max_tokens is not None`. |

Need to see: none. `format_context` (`claude_integration.py:57-61`) delegates `compact=True` to `format_compact`. `domains_covered` is the set of truth-class names (`retriever.py:152-166`), so the compact header is consistent with that field. Behaviour of a live index was not executed.

## PACKET C-0157

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/retrieval/claude_integration.py:210-211` | The wrapper always passes `_rag_context` and `_rag_context_str` as keywords. | Injection should be visible only to callees that accept those parameters (or `**kwargs`). A plain function should still run. | `@rag_grounded` on `def task(task_description: str)` then `task(task_description="hello")` raises `TypeError` for an unexpected keyword. | High | 93 | Build the extra kwargs only when the signature accepts them, or require `**kwargs` and document it. |
| 2 | `src/retrieval/claude_integration.py:207-209` | If `task_description` is not a keyword, the query is `args[0]`. On a method, `args[0]` is `self`. Any truthy object is stringified and retrieved. | The query should be the task description argument, not the receiver. | `class Box` with `@rag_grounded` on `run(self, task_description: str, **kwargs)` called as `Box().run("real question")` retrieves `str(self)` (`"<Box object at ...>"`). | High | 90 | Resolve `task_description` by parameter name (`inspect.signature`), and skip `self`/`cls`. |

Need to see: none. `GroundingGate.__init__`, `is_active`, and `_env_required` are not called by `rag_grounded`. The call-graph edge from this wrapper to the gate is not in the source. SPEC UNKNOWN on whether the decorator must also enforce `RAG_ENTERPRISE_MODE`: DOCUMENTATION GAP, not a second defect.

High tests (both fail on current code):

```python
def test_rag_grounded_plain_signature_rejects_injected_kwargs(monkeypatch):
    import retrieval.claude_integration as ci
    monkeypatch.setattr(ci, "get_context", lambda *a, **k: object())
    monkeypatch.setattr(ci, "format_context", lambda ctx, compact=False: "")
    @ci.rag_grounded
    def task(task_description: str) -> str:
        return task_description
    assert task(task_description="hello") == "hello"


def test_rag_grounded_method_queries_the_task_text(monkeypatch):
    import retrieval.claude_integration as ci
    seen = {}
    def fake_get_context(query, *a, **k):
        seen["query"] = query
        return type("Ctx", (), {"query": query})()
    monkeypatch.setattr(ci, "get_context", fake_get_context)
    monkeypatch.setattr(ci, "format_context", lambda ctx, compact=False: "")
    class Box:
        @ci.rag_grounded
        def run(self, task_description: str, **kwargs):
            return kwargs["_rag_context"].query
    Box().run("real question")
    assert seen["query"] == "real question"
```

## PACKET C-0158

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/retrieval/claude_integration.py:92-102` and `:194` | `_ground_ids` binds the first module-level callable among `ground`, `ground_id`, `verify_id`, `lookup`, `adjudicate`. `src/governance/semantic_grounding.py` has none of those. The only `ground` is `SemanticGrounder.ground` (`semantic_grounding.py:418`); the one-argument evidence API is `SemanticGrounder.ground_evidence` (`:879`). Every id becomes `UNKNOWN` with detail `semantic_grounding has no callable ground/lookup API`. `EnterpriseGate` sets `grounded` when `refused` is empty and `spans >= min_chunks`. `UNKNOWN` and `UNANSWERABLE` are not refusals, so a retrieved span count alone yields `grounded=True` and `score=1.0`. The module header says ids are routed through `semantic_grounding` and REFUSED is returned verbatim. | Call `SemanticGrounder` and copy `Grounding.status`. `grounded` should be true only when the required ids came back GROUNDED. REFUSED, UNKNOWN, and UNANSWERABLE must not become a pass. | `_ground_ids(["F-048"])` returns `status=="UNKNOWN"` and that detail. `EnterpriseGate.verify("F-048")` with one hit and `min_chunks=1` sets `grounded=True` even though no id was grounded. An import failure (`:80-83`) returns `UNANSWERABLE` and the same span check still passes. | High | 95 | Load `SemanticGrounder`, call `ground_evidence` (or `ground("EVIDENCE", id)`), read `Grounding.status` / `to_dict()["status"]`, and set `grounded` only if every id is `GROUNDED` and `spans >= min_chunks`. |
| 2 | `src/retrieval/claude_integration.py:192` and `:195` | `GroundingGate.verify` already calls `retrieve_assembly(query, top_k=_RT["verify_top_k"])`. `EnterpriseGate.verify` calls `retrieve_assembly(task_description)` again with the signature default `top_k=10` and no `verify_top_k`. Each call records one query event and one latency event. | Reuse the first assembly's chunk ids. A second search must pass the same `top_k`. | Active `retrieval_params.verify_top_k` is 10, so the two caps match today. Setting `verify_top_k` to 3 makes `spans` follow 3 and `retrieved_chunks` follow 10. Either way `Monitor._queries` gains four events per verify. | Med | 95 | Keep the `ContextAssembly` from the first call and set `retrieved_chunks` from `ctx.chunks`. |
| 3 | `src/retrieval/monitor.py:87-96` and `:181` | `record_query_latency` appends the latency event onto `self._queries`. `snapshot().total_queries` is `len(self._queries)`. | Latency should not increment the query count. `record_query` is the query event. | One `retrieve_assembly` calls both recorders. `total_queries` increases by 2. `EnterpriseGate.verify` increases it by 4. | Med | 92 | Append latency to a separate list, or count only `event=="query"`. |
| 4 | `src/retrieval/claude_integration.py:126-129` | Any status whose uppercased text contains the substring `REFUSED` is rewritten to `REFUSED`. | Only an exact `REFUSED` status should refuse. | Status `"NOT_REFUSED"` becomes `"REFUSED"`, so `EnterpriseGate` clears `grounded`. | Med | 85 | Compare with `== "REFUSED"` after normalizing the known vocabulary. |
| 5 | `src/retrieval/claude_integration.py:161` and `:197`; `tests/test_retrieval_pipeline.py:292` | `ok` is always `True`, including when `refused` is non-empty. `reason` is the note string. The existing test expects `"Insufficient evidence"` in `reason` when `grounded` is false. That phrase is not produced. | If `ok` means the call returned, the test contract is a DOCUMENTATION GAP. If `reason` must explain a span miss, the note is the wrong string. | Empty index: `spans==0`, `min_chunks==1`, `grounded` is false, `reason` is `"retrieval is not grounding; statuses are verbatim"`. The test assertion does not hold. Not executed this turn. | Low | 88 | Set `reason` from the span floor when `spans < min_chunks`, and do not treat `ok` as the grounding bit. |

Need to see: `?.retrieve` is `Retriever.retrieve` via `RetrievalPipeline.retrieve_assembly` (`src/retrieval/__init__.py:117-124`). `HybridResult.ids` is a `str` (`retriever.py:47`), so `.split(",")` matches. Packet line `top_k=10` is stale; source uses `_RT["verify_top_k"]`. Importing `semantic_grounding` and running `EnterpriseGate.verify` were not executed (UNVERIFIED). The missing lookup names are from reading the module. F-054 is not this defect.

High test (fails on current code):

```python
def test_ground_ids_lookup_names_miss_the_real_api():
    import governance.semantic_grounding as sg
    names = ("ground", "ground_id", "verify_id", "lookup", "adjudicate")
    assert any(callable(getattr(sg, name, None)) for name in names)
    # SemanticGrounder.ground_evidence exists; none of the names above do.
```

## PACKET C-0161

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/retrieval/corpus.py:164-167`; `config.py:219` | A bare exclude token that is not a whole segment falls through to `pat in segments[-1]`. `venv` therefore matches any filename that contains those characters. The segment test already drops a `venv` directory. | `venv` should exclude the directory segment. A filename that merely contains `venv` should stay unless it is listed as its own fragment. | `docs/plans/venv-ps-d-tradelatest-python-zazzy-simon.md` is under `docs/**/*.md`. `venv` is not a segment; it is a substring of the filename, so `_should_exclude` returns true and `discover` skips the file. `discover()` was not executed (UNVERIFIED); the predicate result follows from the source. | Med | 92 | Apply the filename-fragment branch only to patterns that are declared as fragments (`master_crypto_training`). Keep `venv` on the segment test alone. |
| 2 | `src/retrieval/corpus.py:176` and `:188` | `read_text(..., errors="replace")` turns undecodable bytes into U+FFFD and hashes that replacement. The sha is not a hash of the file bytes. Two different binary failures can collapse to one hash and the later path is dropped. | Unreadable text should be skipped or hashed from the original bytes. Replacement text should not be the dedupe key. | Two files whose only difference is an invalid UTF-8 byte can share one post-replacement sha. The sorted-later path is omitted. | Low | 80 | Hash `path.read_bytes()`, and skip or flag a decode error instead of indexing U+FFFD. |
| 3 | `src/retrieval/corpus.py:199` | Symbol enrichment runs only when `path.suffix == ".py"`. `Chunker.chunk` uses `suffix.lower()`. | The same suffix rule should decide that a file is Python. | A file named `module.PY` is chunked with the AST path and stored with no `metadata["symbols"]`. | Low | 78 | Compare `path.suffix.lower() == ".py"`. |

Need to see: `?.sha256` is `hashlib.sha256` at `corpus.py:188`. `?.search` is not a call in these functions. `classify_path` first-match rules were read (`truth_tier.py:119-217`); no mis-order showed up on the included prefixes. Packet text `len(content.strip()) < 10` is stale; source uses `_RT["min_content_chars"]`, which is 10 on active `v2_htfcrt_2026_08`. `discover_domain` is an alias of `discover_class` and filters `truth_class` (`corpus.py:120-127`); that matches `test_discover_domain_filter`.

## PACKET C-0162

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/retrieval/embedding.py:5-6` and `:58-64` | The module says the embedder is thread-safe for concurrent retrieval. `_get_model` checks `self._model is None` and assigns it with no lock. Two callers can both construct a `SentenceTransformer`. | Lazy init should publish a single model before concurrent `encode` calls. | Two threads call `embed_batch` on a fresh `Embedder`. Both observe `_model is None` and both run `SentenceTransformer(...)`. | Med | 86 | Hold a lock around the check-and-load, and publish `_model` once. |

Need to see: `sentence-transformers` `encode([])` and whether a one-row encode ever returns a 1-d array. Not executed (UNVERIFIED). `embedding_dim` is documented unused on `RetrievalConfig` (`config.py:54`). `normalize_embeddings=True` matches `test_embed_normalized`. No High issue.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
