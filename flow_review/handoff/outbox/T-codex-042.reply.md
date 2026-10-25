Created 18 test files, listed by nodeid below. Commit SHA: **NONE**.

All paths are relative to `C:\Tradelatest-codex-clone`.

| Created file and nodeid | `--runxfail` result | Evidence |
|---|---|---|
| `tests/flow_review/test_frc_377.py::test_contract` | FAIL | ID routing displaces explicit path |
| `tests/flow_review/test_frc_378.py::test_contract` | FAIL | Excluded row fills routing cap |
| `tests/flow_review/test_frc_379.py::test_contract` | FAIL | Path fragment matches across boundaries |
| `tests/flow_review/test_frc_380.py::test_contract` | INSUFFICIENT | No alias-boundary contract established |
| `tests/flow_review/test_frc_384.py::test_contract` | FAIL | Snapshot relevance remains zero |
| `tests/flow_review/test_frc_386.py::test_contract` | INSUFFICIENT | No domain-count producer/input contract |
| `tests/flow_review/test_frc_390.py::test_contract` | FAIL | Requested domain disappears after truncation |
| `tests/flow_review/test_frc_391.py::test_contract` | FAIL | Backfill overrides historical policy |
| `tests/flow_review/test_frc_392.py::test_contract` | FAIL | Backfill bypasses minimum score |
| `tests/flow_review/test_frc_394.py::test_contract` | INSUFFICIENT | JSONL fallback is deliberate; propagation requirement unestablished |
| `tests/flow_review/test_frc_396.py::test_contract` | FAIL | Deleted chunk remains searchable |
| `tests/flow_review/test_frc_397.py::test_contract` | FAIL | Both empty/nonempty mismatches accepted |
| `tests/flow_review/test_frc_398.py::test_contract` | INSUFFICIENT | Visibility before subsequent `persist()` unestablished |
| `tests/flow_review/test_frc_401.py::test_contract` | FAIL | Missing `RetrievalConfig.structural_boost` |
| `tests/flow_review/test_frc_402.py::test_contract` | FAIL | Structural result bypasses domain filter |
| `tests/flow_review/test_frc_403.py::test_contract` | FAIL | Heading `id` matches `consider` |
| `tests/flow_review/test_frc_405.py::test_contract` | FAIL | Repeated-token BM25 differs between backends |
| `tests/flow_review/test_frc_407.py::test_contract` | INSUFFICIENT | Disjoint identities establish no shared-field disagreement |

Additional files created under `tests/flow_review/`:

- `_t042_support.py`
- `T-codex-042.impact.json`
- `T-codex-042.completion.json`
- `T-codex-042.completion.log`
- `T-codex-042.doc_citations.log`
- `T-codex-042.raw.log`
- `T-codex-042.raw.xml`
- `T-codex-042.marked.log`
- `T-codex-042.marked.xml`

Generated scratch directories: `.tmp_t042_{raw,raw2,final_raw,marked,governance,citations}/`, `.deps_t042_wheel/`, and root `.codex-test-deps/`.

Validation: **13 failed, five skipped under `--runxfail`; 13 strict xfailed, five skipped normally.** Backend probes test production Python logic through a SQLite SQL double; they do not verify Parquet I/O.

Required governance checks: **16 passed, one failed**. Existing citation drift and pre-existing temporary copies fail `test_every_code_citation_resolves`. No tracked diff; no commits or production edits.

```text
CURRENT_TASK: T-codex-042 — Tier C handoff 05 regression tests.
NEXT_10_STEPS: Review delivered evidence; resolve the existing citation floor separately.
CONTEXT_DELTA: 18 row files created; 13 failures reproduced; five rows INSUFFICIENT EVIDENCE.
FOR_NEXT_MODEL: Claude — review tests and failure evidence.
PROMPT_FOR_NEXT_MODEL: Rerun the listed nodeids with --runxfail. Preserve evidence skips and strict xfails. Review the SQL double and isolated FRC-401 settings before accepting conclusions. Apply no production fixes without separate authorization.
CONFIRMATION: YES — tests delivered in the standalone clone; commit SHA NONE.
```

SESSION LOG ENTRY — 2026-10-24; Topic: T-codex-042; Output: regression files and verified results; Belief update: 13 executable violations reproduced; Open question: five contracts unestablished; Next step: independent review.

Automatic approval review rejected removal of the unused temporary DuckDB dependency directory as blocked by policy; it remains listed above.

STATUS: BLOCKED - required documentation citation floor fails; regression files and results delivered.
checked: 2026-10-26 tracker imported the failing tests and helpers from the clone and re-ran every file with --runxfail on the D tree: 110 files fail as claimed (normal run 110 xfailed, strict); 49 skip placeholders (INSUFFICIENT EVIDENCE) not committed. Per-row nodeids: flow_review/handoff/codex_results_t040-044.json
