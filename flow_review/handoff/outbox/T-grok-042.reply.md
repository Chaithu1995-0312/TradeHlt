I'll read the handoff and follow it with file reads and search only — no edits and no commands.Six packets are in the file. I'll read the source each one cites and match the reply format used in earlier handoffs.The packet set is six clock and corpus reviews. I'll read the cited functions and the omitted helpers they depend on.The reply file was not written. This turn forbids file edits. Nothing was executed. Runtime results below are UNVERIFIED. Line numbers match the current source.

## PACKET B-0001

no findings

Need to see:
- Resolved by read: `ClockDef.shift` (`clock_contract.py:96-101`) is `(24h - server_midnight_local) mod 24h`. `from_utc_scalar` and `from_utc_series` add that same timedelta after an IANA conversion to local wall time. That is the inverse of `to_utc_scalar` (`:170-189`): `local = server_wall - shift`, then `utc = zone.localize(local)`. `17:00` yields a 7-hour shift. `observed_utc_offsets` is stored on `ClockDef` and is not read by these functions. `describe` returns the identity fields only.
- `is_identity` is `timezone == "UTC"` and `shift == 0` (`:103-106`). `CalendarSpec.wall` / `wall_series` (`market_calendar.py:52-57`) pass a `ClockDef` whose `server_midnight_local` is the calendar `day_start`. `fx_metals` is `America/New_York` + `17:00`. `configs/data_provenance/market_calendar.json` and the clock registry store `HH:MM`.
- `to_utc_scalar` raises on a DST gap and on a DST overlap (`tests/test_corpus_clock_contract.py:95-102` states that contract). Those source walls are outside the image of the forward map. Round-trip of the standing corpus is asserted at `test_corpus_clock_contract.py:330-332`. That test was not executed. UNVERIFIED.
- F-120 is not re-reported.

High issues: none.

## PACKET B-0004

no findings

Need to see:
- Resolved by read: `suggested_timezone` (`clock_detector.py:432-438`) maps `LOOKS_UTC` to `UTC` and `LOOKS_MT5_SERVER_NY_DST` to `MT5_SERVER_NY_DST`. Any other verdict, including a missing `verdict`, returns `None`. Those two strings are the legacy named kinds in `clock_registry.py:68-70`.
- `cmd_review` (`scripts/governance/review_ohlcv_clocks.py:180-190`) prints the return as an advisory legacy label and returns before any record is written. A declaration still requires `--clock-id` and `--reviewed-by` (`:198-214`). The detector module does not call `save_registry` or set `user_reviewed`.
- F-120 is not re-reported.

High issues: none.

## PACKET B-0005

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/clock_registry.py:89-97` | `normalize_key` calls `Path(path).resolve()` on the stored repo-relative string. A relative path is anchored at the process cwd. `relative_to(_REPO_ROOT)` then either yields a different repo-relative key or falls through to that absolute path. | A stored key `data/mt5/XAUUSD_M15.csv` resolves against `_REPO_ROOT`, so the same corpus keeps one key in every cwd. | The registry record path is `data/mt5/XAUUSD_M15.csv`. The process cwd is `D:\`. `normalize_key` returns `D:/data/mt5/XAUUSD_M15.csv`. `resolve_clock` on `D:\Tradelatest\data\mt5\XAUUSD_M15.csv` looks up `data/mt5/XAUUSD_M15.csv` and reports no record. Outcome of a live process was not executed. UNVERIFIED. | Med | 90 | If `Path(path)` is relative, join it to `_REPO_ROOT` before `resolve()`. |

Need to see:
- Resolved by read: `__post_init__` (`:139-149`) checks a legacy timezone only when `user_reviewed` is true and `clock_id` is empty, and it requires a truthy `reviewed_by`. `resolve_clock` (`:408-418`) still refuses a reviewed record with no `clock_id`, and `require_exact_identity` refuses a provider/broker/clock_id mismatch. That gate is outside this packet's functions. Not filed.
- `save_registry` (`:231-245`) rewrites `records` from the dict it is given and copies the on-disk `clocks` table through `_read_raw`. `cmd_review` and `_declare_clock` load the full map, then save. Not filed.
- `validate_timezone_value` accepts the two named kinds and any `ZoneInfo` name (`:109-119`). Conversion reads `ClockDef.timezone`, which `parse_clock_defs` checks separately. Not filed.
- F-120 is not re-reported.

High issues: none.

## PACKET B-0006

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/clock_registry.py:213` | `load_registry` keys each record with `normalize_key(rec.path)`. For the stored relative path, that call anchors at the process cwd (B-0005). The in-memory map then misses the repo path of the same file. | The loaded key is the repo-relative path of that corpus. | Registry body has one reviewed record whose `path` is `data/mt5/XAUUSD_M15.csv` and whose sha matches the repo file. cwd is `D:\`. `load_registry()["data/mt5/XAUUSD_M15.csv"]` is absent. `resolve_clock` on the repo file raises unreviewed. Not executed. UNVERIFIED. | Med | 90 | Anchor relative record paths at `_REPO_ROOT` inside `normalize_key`. |

Need to see:
- Resolved by read: a missing registry file returns `{}` (`:207-208`). Invalid JSON and a missing `records` key raise `ClockProvenanceError` (`:186-195`). A duplicate normalized key raises (`:214-217`). `from_json` rejects a non-boolean `user_reviewed` (`:166-170`). `resolve_clock` (`:393-406`) compares `sha256_file` to `rec.sha256` and refuses `user_reviewed` false. Not filed.
- `ClockProvenanceError` is `ohlcv_schema.ClockProvenanceError`, imported at `clock_registry.py:53`. Not filed.
- F-120 is not re-reported.

High issues: none.

## PACKET B-0010

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/corpus_store.py:633-635` | `to_source_rows` accepts any frame whose `timestamp_clock` attr is `UTC` and which has a `source_timestamp` column. `corpus_identity` is not read. | The method refuses a frame whose `corpus_identity` is not `self.identity`. | `corpus_b.to_source_rows(corpus_a.frame())` returns corpus A's source cells. The method docstring says a foreign canonical frame is refused. Not executed. UNVERIFIED. | Med | 92 | Raise when `df.attrs.get("corpus_identity") != self.identity`. |
| 2 | `src/data_ingestion/corpus_store.py:636-639` | After the timestamp column is replaced with the source cells, the returned frame still carries `timestamp_clock=UTC`. `DataFrame.drop`, `rename`, and column `take` each call `__finalize__`, which deep-copies `attrs` (`pandas/core/generic.py:4724`, `:1060`, `:4094-4096`). | The returned timestamp column is source-clock text, and `timestamp_clock` says so. | On the XAUUSD MT5 clock, source cell `2024-05-22 01:00:00` is canonical UTC `2024-05-21 22:00:00` (`America/New_York`, shift 7h, EDT). `to_source_rows` puts `2024-05-22 01:00:00` in `timestamp` and leaves `timestamp_clock` as `UTC`. Not executed. UNVERIFIED. | Med | 88 | Set `out.attrs["timestamp_clock"]` to the source state before returning. |

Need to see:
- Resolved by read: `canonical_data` (`corpus_store.py:541-596`) is the one `normalize_view` pass. It appends `source_timestamp` as the original cell. `frame` parses those bytes with `pd.read_csv` and always stamps `timestamp_clock=UTC` (`:616-626`). The parquet `build` path (`:215-234`) is a different parser (`_stream_candles`) and is outside these two methods. Not filed.
- The only `to_source_rows` caller is `unified_replay_harness.py:94`, which writes the frame to CSV immediately. CSV bytes do not carry `attrs`. The in-memory label still contradicts the column. Not filed as a second defect.
- `DoubleNormalizationError` is also raised here when the frame is not canonical (`:633-635`). The class docstring (`clock_contract.py:67-68`) describes the opposite case, an already-canonical view sent through `normalize_view`. No caller catches it. Left as part of the same guard, not a separate row.
- F-119 and F-120 are not re-reported.

High issues: none.

## PACKET B-0021

no findings

Need to see:
- Resolved by read: `load_bound_datasets` (`dataset_registry.py:238-259`) validates every bound record before `projection_spec` reads `timeframes[rule]`. `_validate_record` (`:205-228`) requires each of `H1`/`H4`/`D1`/`W1`/`MN1` to be a direct M15 projection, with `parent_sha256` equal to the canonical artifact hash, and with no projection file path.
- `resolve_canonical` (`:284-303`) sends `XAUUSD_MT5_PHASE1_20260521` through `guard_xauusd_csv_path`. `verify_phase1_frozen_candidate` checks sha256, row count, and start/end (`xauusd_phase1_candidate.py:121-165`). The other two bound XAUUSD datasets are checked with `_verify_artifact_hash` only. Their records omit `legacy_rewrite_target`, so they stay on their own canonical paths. The index lists three datasets (`docs/governance/dataset_identity_registry.json:9-21`). Not filed.
- `projection_spec` has no production caller. The test module calls it. Not filed.

High issues: none.

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: T-grok-042 semantic review of B_batch06 (read-only)
Decision/Output: Reviewed B-0001, B-0004, B-0005, B-0006, B-0010, B-0021 from the packet plus source reads. No High findings. Med: `normalize_key` anchors stored relative paths at the process cwd (B-0005/B-0006); `to_source_rows` accepts another corpus's frame and leaves `timestamp_clock=UTC` on source-clock cells (B-0010). Reply printed here. `flow_review/handoff/outbox/T-grok-042.reply.md` was not written. No shell and no pytest. Those outcomes are UNVERIFIED.
Belief Update / ROI / Goal: Goal: keep corpus clock identity and derived-window lineage honest. Belief: the registry key is repo-relative only while cwd is the repo root, and `to_source_rows` does not enforce the corpus identity its docstring states. Knowledge ROI: medium. Action: anchor `normalize_key` at `_REPO_ROOT` before any clock-gate run from a non-root cwd. Execution is UNVERIFIED.
Open Questions: none that block this review.
Next Step: A construction-protocol turn can apply the `normalize_key` anchor and the `to_source_rows` identity and attr updates, then run the clock-registry and corpus-store tests.
---

STATUS: DONE
checked: 2026-10-24
