# Tier C hand-off 05 to Codex - C_batch21 (T-grok-024) (2026-10-24)

One failing pytest per row under tests/flow_review/test_frc_NNN.py. Use tmp_path/monkeypatch; never write the real tree. Only a failing test confirms;
a passing one is a FALSE ALARM; if the intended behaviour is not established by a repo authority, say INSUFFICIENT EVIDENCE.
The check text says what I verified myself ('Not re-verified' = Grok's claim only). Full rows: flow_review/bugs_C.jsonl.

- **FRC-365** [High] C-0163 `src/retrieval/index_store.py:127` - classify_status runs once on the whole document and the resulting lifecycle status is stamped on every chunk, so one KILLED/SUPERSEDED marker demotes the live sections (and 2+ markers make the whole doc CONFLICTED)
  - check: Code read index_store.py:127-131: status = classify_status(doc.content) before the chunk loop; _chunk_to_row(ch, doc, status). Penalty application (non_live_penalty) per Grok. SPEC UNKNOWN; contract: lifecycle_status is a chunk column.
- **FRC-370** [Med] C-0165 `src/retrieval/lexical.py:1098` - _record_matches accepts any id whose lowercase is a substring of the query (findings.jsonl:1 matches in 'findings.jsonl:12') and limit fills in file order
  - check: Not re-verified by me; Grok source read only. 
- **FRC-371** [Med] C-0167 `src/retrieval/lexical.py:326-347` - load opens the parquet backend whenever both sidecars exist (no projection_status/staleness check, no fallback on read error), so a stale or corrupt sidecar shadows the JSONL
  - check: Code read lexical.py:326-337: 'if chunks_pq.exists() and postings_pq.exists(): self._load_parquet(...); return' with no try/staleness check; JSONL branch is only reached otherwise.
- **FRC-373** [Med] C-0168 `src/retrieval/lexical.py:881` - the id-route loop appends file paths without _passes_filters, so a filtered-out file can occupy the max_files cap
  - check: Not re-verified by me; Grok source read only. 
- **FRC-374** [Med] C-0168 `src/retrieval/lexical.py:657` - symbol boost also fires when the whole query is a substring of the symbol (query 'gate' boosts UltronRiskGate)
  - check: Not re-verified by me; Grok source read only. 
- **FRC-375** [Med] C-0168 `src/retrieval/lexical.py:644,651-675` - non_live_penalty multiplies BM25 only; additive boosts are applied after it
  - check: Not re-verified by me; Grok source read only. 
- **FRC-377** [Med] C-0169 `src/retrieval/lexical.py:809-818` - parquet file-route admits id hits first and stops at max_files before path-alias stems get a slot (memory path does stems first)
  - check: Not re-verified by me; Grok source read only. 
- **FRC-378** [Med] C-0169 `src/retrieval/lexical.py:761-770,932-960` - parquet routing helpers never receive truth_class_filter/include_historical, so filtered-out rows fill the cap
  - check: Not re-verified by me; Grok source read only. 
- **FRC-379** [Med] C-0169 `src/retrieval/lexical.py:189-190` - slash-fragment stems match by substring/endswith instead of path boundaries
  - check: Not re-verified by me; Grok source read only. 
- **FRC-380** [Med] C-0169 `src/retrieval/lexical.py:244-248` - alias keys match by raw substring ('fusion' in 'confusion')
  - check: Not re-verified by me; Grok source read only. 
- **FRC-384** [High] C-0171 `src/retrieval/monitor.py:140-156` - record_relevance writes only to the log, never to the in-memory deque snapshot() reads, so recall_at_k and mrr in snapshot are always 0.0
  - check: Code read monitor.py:125-157: record_relevance builds the event and calls self._append_log(event) only; snapshot() filters self._queries for event == 'relevance' (lines 150-153).
- **FRC-386** [Med] C-0171 `src/retrieval/monitor.py:174-188` - per_domain_chunks is always {} although the comment says it comes from the last index event
  - check: Not re-verified by me; Grok source read only. 
- **FRC-390** [Med] C-0172 `src/retrieval/retriever.py:129-139` - ensure_domains backfill is sorted back into the score list and cut to k, so a low-score backfill chunk disappears
  - check: Code read retriever.py:128-139: hybrid.extend(backfill); sort by score; hybrid[:k].
- **FRC-391** [Med] C-0172 `src/retrieval/retriever.py:134-136` - backfill search always uses include_historical=True
  - check: Code read line 134-136.
- **FRC-392** [Med] C-0172 `src/retrieval/retriever.py:126-137` - min_score filters only the main hits, not the backfill
  - check: Code read: min_score filter (lines 126-127) precedes the backfill extend.
- **FRC-394** [Med] C-0172 `src/retrieval/lexical.py:1045-1049` - any exception from the records.parquet lookup is swallowed
  - check: Not re-verified by me; Grok source read only. 
- **FRC-396** [Med] C-0173 `src/retrieval/vector_store.py:346-353` - delete_collection leaves _chunk_texts/_chunk_metadata/_keyword_index populated, so hybrid_search keeps ranking deleted chunks
  - check: Code read vector_store.py:346-353: only the Chroma collection and _collection are reset.
- **FRC-397** [Med] C-0173 `src/retrieval/vector_store.py:99-101` - add_chunks returns silently when chunks or embeddings is empty even if the other is not
  - check: Not re-verified by me; Grok source read only. 
- **FRC-398** [Med] C-0173 `src/retrieval/vector_store.py:127-146` - add_chunks does not rebuild the keyword index after the first persist
  - check: Not re-verified by me; Grok source read only. 
- **FRC-401** [Med] C-0174 `src/retrieval/vector_store.py:259,267,281` - hybrid_search reads config.structural_boost and config.hybrid_alpha, which RetrievalConfig does not define
  - check: grep config.py / vector_store.py: structural_boost and hybrid_alpha appear only in vector_store.py (no RetrievalConfig field). Reach depends on VectorStore being used (Chroma/vector path); not re-checked.
- **FRC-402** [Med] C-0174 `src/retrieval/vector_store.py:172-183,307-315` - structural boost ignores domain_filter, so other-domain chunks enter the fused top-k
  - check: Not re-verified by me; Grok source read only. 
- **FRC-403** [Med] C-0174 `src/retrieval/vector_store.py:250-266` - structural boost uses substring tests (heading 'id' matches 'consider')
  - check: Not re-verified by me; Grok source read only. 
- **FRC-405** [Med] C-0212 `src/retrieval/lexical.py:534-548 vs 564` - in-memory BM25 adds the term score once per repeated query token while the parquet backend uniques the terms
  - check: Code read lexical.py:564 ('uniq = list(dict.fromkeys(q_terms))' in the parquet path); the in-memory loop per repeated token is Grok's read of :534-548 (not re-opened). Module header says same formula.
- **FRC-407** [Med] C-0212 `src/utils/duckdb_query.py:319-338` - cross-view lineage check compares run ids and shas only among views that populate them, so disjoint attributable views pass
  - check: Not re-verified by me; Grok source read only. 
