I'll read the handoff and follow it with file reads and search only. No edits and no commands.The packet file continues past the first six reviews. I'll read the rest, then check the source only where a claim depends on code that isn't in the packet.The batch is six packets. I'll read the surrounding source where the snippets leave a behavior unresolved, and I'll match an existing reply's format.Review is file-read only. Nothing was executed. Runtime claims below are unverified.

## PACKET C-0227

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/parquet_store.py:727-749` | When `manifest["partition_by"]` is set, `verify_projection` compares `Counter(_canonical(...))` and returns. `_canonical` uses `sort_keys=True` (`:650`). `_order_violation` (`:653-668`) never runs. A stable flatten group whose key order changed still has the same canonical text, so `ok` stays true. The order check exists because `features_dict.values()` follows that order (`:656-660`). `scripts/research/emit_bar_structure_snapshots.py:115-116` calls this path with `partition_by="crt_state_after"`. | A partitioned projection fails verification when a stable flatten group's key order differs from the source, the same rule the non-partitioned loop applies at `:761-770`. | Two rows `{"kind":"A","features":{"alpha":1,"zeta":2}}` and `{"kind":"B","features":{"alpha":3,"zeta":4}}`, compacted with `partition_by="kind"`. Rewrite manifest `columns.features.children` to `["zeta","alpha"]`. `verify_projection` returns `ok` true. Not executed. | High | 91 | Run `_order_violation` on aligned pairs, or on one pair per canonical key, before the partitioned return. |
| 2 | `src/utils/parquet_store.py:754-774` | The non-partitioned loop uses `zip(_source(), _projected())`. `zip` stops at the shorter iterator. The only length check is `rows != manifest["rows"]`. `compact_jsonl` sets `manifest["rows"]` from the source write count (`:501`). A projection with a matching prefix and extra trailing rows keeps `rows == manifest["rows"]` and returns `ok` true. The module contract says a projection must not contain rows the source does not (`parquet_store.py:21-23`). | Both iterators are exhausted. Any unmatched tail increments `mismatches` and sets `ok` false. | Source `{"a":1}` then `{"a":2}`. Manifest `rows` is 2. Replace the parquet file with rows `1, 2, 9` under the same schema. `verify_projection` returns `ok` true. Not executed. | High | 90 | After `zip`, drain both iterators and add the leftover counts to `mismatches`. |
| 3 | `src/utils/parquet_store.py:737-742` | On a partitioned multiset mismatch, `first_mismatch.diff` is `_diff` of one arbitrary unmatched source record and one arbitrary unmatched projection record. Those two records are not a pair. | `first_mismatch` shows one full unmatched source record and one full unmatched projection record, each labeled as unmatched. | Source extra `{"id":1}` and projection extra `{"id":2}`. The diff reads as a changed `id`. Not executed. | Low | 84 | Store the two canonical records under separate keys and skip `_diff` unless a shared identity lines them up. |
| 4 | `src/utils/parquet_store.py:706-707` | A non-`FRESH` status returns `{ok, rows, mismatches, reason}` and omits `first_mismatch`. The docstring at `:701` lists `first_mismatch` in every return. `mismatches` is `-1`. | The same four keys are always present. `mismatches` is `0` when no rows were compared, and `reason` carries the status. | `verify_projection` on a JSONL path with no sidecar. A caller that reads `result["first_mismatch"]` raises `KeyError`. Not executed. | Low | 96 | Add `"first_mismatch": None` to the early return. |

Need to see: none. Resolved by read: `projection_status` (`:121-143`) compares source size and mtime only, so an edited parquet file stays `FRESH`. `_decode_row` (`:563-564`) rebuilds a flatten dict in manifest `children` order. The non-partitioned test `test_verify_catches_a_reordered_flatten_group` (`tests/test_parquet_store.py:194-209`) covers that case only when `partition_by` is absent. `test_verify_detects_a_corrupted_projection` (`:244-258`) rewrites the same row count.

```python
def test_partitioned_verify_rejects_reordered_flatten_keys(tmp_path):
    from utils.parquet_store import compact_jsonl, manifest_path, verify_projection
    import json
    src = tmp_path / "p.jsonl"
    src.write_text(
        '{"kind":"A","features":{"alpha":1,"zeta":2}}\n'
        '{"kind":"B","features":{"alpha":3,"zeta":4}}\n',
        encoding="utf-8",
    )
    compact_jsonl(src, partition_by="kind")
    mp = manifest_path(src)
    m = json.loads(mp.read_text(encoding="utf-8"))
    m["columns"]["features"]["children"] = ["zeta", "alpha"]
    mp.write_text(json.dumps(m), encoding="utf-8")
    assert verify_projection(src)["ok"] is False
```

This fails on current code (`ok` stays true). Not executed.

```python
def test_verify_rejects_extra_trailing_projection_rows(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    from utils.parquet_store import compact_jsonl, projection_path, verify_projection
    src = tmp_path / "c.jsonl"
    src.write_text('{"a": 1}\n{"a": 2}\n', encoding="utf-8")
    compact_jsonl(src)
    pq.write_table(pa.table({"a": [1, 2, 9]}), projection_path(src))
    assert verify_projection(src)["ok"] is False
```

This fails on current code (`ok` stays true). Not executed.

## PACKET C-0209

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/config_dumper.py:109-115` | `OSError` from `open` or `json.dump` is logged and the function returns `str(path)`. The docstring (`:64`, `:80`) says that string is the path of the written file. `BacktestRunner.run` (`backtest_v2.py:3215-3222`) logs that path as a completed dump. | A failed write raises, or the return is paired with an explicit failure the caller records. | `output_dir` on a full volume, or a path whose parent cannot be opened after `mkdir`. The caller stores the path and logs "Full config dumped". Not executed. | Med | 93 | Re-raise `OSError`, or return `""` after the warning and let the caller branch on it. |
| 2 | `src/utils/config_dumper.py:82-86` and `:117` | The return is `str(out / filename)` with the default `output_dir` `"logs/config_dumps"`. `Path.resolve()` is not applied. | The returned string is absolute, as `:80` states. | `dump_config({"config_version": "v"}, "EURUSD", "r1")` returns a relative `logs/config_dumps/EURUSD_r1_config.json`. Not executed. | Low | 96 | `return str(path.resolve())` on the success path only. |
| 3 | `src/utils/config_dumper.py:30-42` and `:109-111` | `datetime.time` becomes `"%H:%M"` and `datetime` becomes `isoformat()`. `datetime.date`, `pathlib.Path`, a non-str `Enum`, and a multi-element `numpy.ndarray` (`ndarray.item()` raises `ValueError` because `hasattr(item)` is true) fall through. `json.dump` then raises `TypeError` or `ValueError`. The handler catches only `OSError`, after `open` has created the file. | Those values become JSON text, or the helper raises before `open`. | `dump_config({"when": date(2026, 10, 24)}, "XAUUSD", "r1")`. The call raises `TypeError` and leaves an empty file. Not executed. Session windows from `production_config.py:484` are `time(h, m)`, so `"%H:%M"` keeps those values. | Low | 88 | Convert `date` and `Path`, and call `ndarray.tolist()` when `item()` is the wrong shape. Catch serialization errors before treating the path as written. |

Need to see: none. The `except Exception` around `PROD_VERSION` (`:91-95`) matches the comment above it. `payload.update(metadata)` (`:107`) is the overwrite guard described at `:105-106`.

No High issues.

## PACKET C-0210

no findings

`safe_print` writes the joined text and, on `UnicodeEncodeError`, writes `sanitize_for_console` for that stream's encoding (`console_safe.py:28-31`). `sanitize_for_console` round-trips through `encode(..., errors="replace")` (`:18-19`). `SafeStreamHandler.emit` owns the write so `StreamHandler.handleError` does not swallow the first encode failure (`:41-53`). `tests/test_console_safe.py:26-30` and `:39-51` encode the same contract with a cp1252 stream. Those tests were not re-run.

Need to see: none.

No High issues.

## PACKET C-0211

F-064 is already recorded and is not restated.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/duckdb_query.py:166-175` and `:229-234` | `_redact_sql_for_keyword_scan` removes block comments (`/\*.*?\*/`) and line comments (`--[^\n]*`) before it removes string literals. A `/*` or `--` inside a quoted string starts that removal and deletes the following SQL, including `COPY`. `__getattr__` then calls the real `execute` because the screened text has no denied word. The module doctrine is that `execute` text is screened so a write is refused (`duckdb_query.py:10`, `:44-47`). The pre-fix exploit in `tests/test_duckdb_query.py:144-149` is `execute("COPY ... TO ...")`. | Comment stripping runs on text whose string and identifier literals are already replaced, so a marker inside quotes cannot hide a later keyword. | `con.execute("SELECT '/*'; COPY (SELECT 1 AS x) TO 'out.parquet' (FORMAT PARQUET); SELECT '*/'")` or `con.execute("SELECT '--'; COPY (SELECT 1 AS x) TO 'out.parquet' (FORMAT PARQUET)")`. The redactor's scanned text is `SELECT '`. Whether DuckDB runs the second statement was not executed. | High | 78 | Replace string and quoted-identifier spans with spaces first. Run the comment patterns on what remains. Refuse when the original text still contains a denied keyword outside those spans. |
| 2 | `src/utils/duckdb_query.py:231-233` | For a name in `_sql_methods`, a non-`str` first argument skips `_refuse_if_write_sql` and the underlying call still runs. | A non-string query is refused, or it is decoded and screened, before the call. | `con.execute(b"COPY t TO 'out.parquet'")` if the driver accepts bytes. Acceptance was not executed. | Low | 55 | Refuse when the SQL argument is missing or is not `str`. |

Need to see: whether installed DuckDB runs both statements in one `execute` (package not present under the searched `venv` tree). Whether `DuckDBPyRelation.query(virtual_name, sql)` exists: `_ReadOnlyRelation` leaves `_sql_methods` empty (`:242-243`), so a relation string method is not screened. The write names that are denied are the set at `:121-125`.

```python
def test_readonly_execute_cannot_hide_copy_in_a_string(tmp_path):
    from tests.test_duckdb_query import _one_view
    from utils.duckdb_query import WriteRefusedError
    con = _one_view(tmp_path)
    out = tmp_path / "escaped.parquet"
    sql = (
        "SELECT '/*'; COPY (SELECT 1 AS x) TO '"
        + out.as_posix()
        + "' (FORMAT PARQUET); SELECT '*/'"
    )
    with __import__("pytest").raises(WriteRefusedError):
        con.execute(sql)
    assert not out.exists()
```

This fails on current code: `WriteRefusedError` is not raised from the redactor. Not executed.

## PACKET C-0213

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/engine_telemetry.py:144-154` | `result.get("score", <fallback>)` returns `None` when the key exists. `float(None)` raises `TypeError` before `final_score`, `capital_quality_score`, or `opportunity_score` is read. The same pattern is on `confidence`. | A present `None` is treated as missing and the next key is used. A dict with no numeric score stores a null score. | `emit({"score": None, "final_score": 0.8})` raises `TypeError`. Not executed. | Med | 95 | Walk the keys and skip values that are `None` or not numeric. |
| 2 | `src/utils/engine_telemetry.py:224-228` | `set_features` keeps values for which `isinstance(v, (int, float))` is true, then `round(float(v), 6)`. A `numpy.int64` fails that test in current NumPy, so the key is omitted. A `numpy.float64` passes `isinstance(..., float)` and is kept. The docstring says the snapshot is numeric-only. The `isinstance` split was not executed. | Every real number in the dict is stored, including NumPy integer scalars. | `set_features({"bars": np.int64(3), "atr": np.float64(1.25)})` stores `atr` only. Not executed. | Med | 82 | Accept `numbers.Real` and NumPy scalars via `.item()`, and decide explicitly whether `bool` stays. |
| 3 | `src/utils/engine_telemetry.py:162` | `failure_mode or result.get("reason")` copies any truthy `reason` into `failure_mode` when the caller leaves `failure_mode` at `None`. | `failure_mode` stays null unless the caller passes one, or unless `reason` is taken from a documented failure field. | `emit({"score": 1.0, "reason": "pass"})` records `failure_mode` `"pass"`. Not executed. | Low | 80 | Record `result.get("reason")` under its own key. Leave `failure_mode` as the argument. |

Need to see: none. Resolved by read: `record` is decorated with `@contextmanager` (`:117`). `EngineTelemetry.__init__` sets `_span` to a `TelemetrySpan` whose `latency_ms` is `0.0` (`:115`, `:80-82`). `DecisionLineage._ts` (`:215`) is a local `strftime` with a literal `Z` and has no reader in this module.

No High issues.

## PACKET C-0214

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/engine_telemetry.py:239` | `passed` is `bool(result.get("passed", True))`. A result that reports failure only through `score` and `reason` is stored as `passed` true. Rejects of that shape are `trap_validator_engine.py:58` (`{"score": 0.0, "reason": "data_integrity_failed"}`) and `candle_commitment.py:84`. | A missing `passed` stays missing, or becomes false when `reason` is present and `score` is `0`. | `add_engine("trap", {"score": 0.0, "reason": "data_integrity_failed"})` appends `passed` true. Not executed. | High | 88 | Default `passed` to false. Read an explicit `passed` only when the key exists. |
| 2 | `src/utils/engine_telemetry.py:234-238` | The score chain is `score`, `final_score`, `capital_quality_score`, then `0.0`. `EngineTelemetry.emit` (`:144-148`) also reads `opportunity_score`. A present `score: None` raises `TypeError` before the fallbacks. | The lineage score uses the same keys as `emit`, and a present `None` falls through. | `add_engine("zone", {"opportunity_score": 0.91})` stores `score` `0.0` and `passed` true. `{"score": None, "final_score": 0.4}` raises. Not executed. | Med | 90 | Share one extractor with `emit`, including `opportunity_score`, and skip `None`. |
| 3 | `src/utils/engine_telemetry.py:63-71` | Any `Exception` from `make_event_envelope`, including a `RuntimeError` inside it, is replaced with a fallback dict that has no `event_id`, `generation`, or `schema_hash`. `flush` (`:267-274`) still appends that dict. The docstring at `:53` names an import error. | Import failure is the only fallback. Any other exception is logged and `flush` does not write a partial envelope. | Monkeypatch `make_event_envelope` to raise `RuntimeError`. `flush` writes the fallback object. Not executed. | Med | 92 | Catch `ImportError` only. Let other exceptions reach `_append_jsonl`'s logged failure path. |
| 4 | `src/utils/engine_telemetry.py:69` | The fallback `timestamp` is `time.strftime("%Y-%m-%dT%H:%M:%SZ")`. `strftime` formats local time. The suffix is a literal `Z`. The success path returns `make_event_envelope`, which uses the same call (`event_fabric.py:153`) while its module header calls the field an ISO-8601 UTC string (`event_fabric.py:13`). | The stamp is `time.gmtime()` or `datetime.now(timezone.utc)`. | On a host at UTC+5:30, 10:00 local is written as `10:00:00Z`. Not executed. | Med | 94 | Format with `time.gmtime()` in both the fallback and `make_event_envelope`. |
| 5 | `src/utils/engine_telemetry.py:240` | `str(result.get("reason", result.get("reject_reason", "")))` turns a present `None` into the text `"None"`. | A null reason is stored as `""`. | `{"score": 1, "passed": True, "reason": None}` stores `reason` `"None"`. Not executed. | Low | 95 | Use `""` when the chosen reason is `None`. |

Need to see: none. `flush` has no `try` of its own. Write failures are swallowed in `_append_jsonl` (`:47-48`), which matches that helper's docstring. The call-graph note that `emit` calls `add_engine` does not match `emit` (`:128-177`), which never builds a `DecisionLineage`.

```python
def test_add_engine_does_not_record_a_reason_only_reject_as_passed():
    from utils.engine_telemetry import DecisionLineage
    lineage = DecisionLineage("d1")
    lineage.add_engine(
        "trap",
        {"score": 0.0, "reason": "data_integrity_failed"},
    )
    assert lineage._engines[0]["passed"] is False
```

This fails on current code (`passed` is true). Not executed.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
