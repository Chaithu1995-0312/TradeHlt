I will read the handoff and follow it with file reads and search only. No edits and no commands.The packet file continues past C-0124. I will read the rest before reviewing.The batch is six packets. I will read the surrounding source where a snippet leaves the behavior unresolved.Review is file-read only. Nothing was executed. Runtime claims below are unverified.

## PACKET C-0146

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/replay/replay_memory_engine.py:387-392` and `src/utils/parquet_store.py:615-624` | On `FRESH`, `_parse_jsonl` appends every object from `iter_records` and returns. `iter_records` yields decoded Parquet rows inside `try`, and on any later `Exception` it also `yield from` the whole JSONL file. Rows already yielded stay in the result, then the JSONL rows are appended. The fast path never reaches the `JSONL_CORRUPTION` accounting at `:422-435`. | A projection read that fails is discarded. The function returns one pass over the source. Corrupt JSONL lines still go through the line-numbered integrity path. | A projection whose first batch decodes and whose second batch raises. The same opportunity is appended once from Parquet and again from JSONL. Not executed. | High | 93 | Catch the projection error before any yield is committed, or have `iter_records` close the failed generator and start the JSONL pass clean. On that fallback, run the raw-line integrity path. |
| 2 | `src/replay/replay_memory_engine.py:312-318` | Any exception from `read_text` or `json.loads`, including `JSONDecodeError` and `OSError`, returns `None`. A missing file also returns `None` (`:313-314`). `_load` (`:284`) stores that `None` and continues. `_assign_cluster` (`:482-483`) then returns `0` for every record. The load log at `:302-305` still reports success. | A corrupt registry is logged as a load failure. It stays distinguishable from a missing file. | `models/zone_registry.json` whose first byte is `{`. Every record’s `cluster_id` is `0`. Not executed. | Med | 92 | Catch `OSError` and `json.JSONDecodeError`, log the path and the error, and return `None` only for a missing file. |
| 3 | `src/replay/replay_memory_engine.py:383-392` and `src/utils/parquet_store.py:121-143` | `projection_status(path)` is called with `strict=False`. `FRESH` means source size and `mtime_ns` match the manifest (`:139-143`). The comment at `:383-386` treats `FRESH` as a record-for-record verification. A Parquet file replaced in place, with the JSONL size and mtime unchanged, stays `FRESH`. The fast path serves those rows and skips integrity events. | The branch that skips integrity checks is taken only after a content check of the projection, or `projection_status(..., strict=True)` is used on this path. | Build a projection, overwrite the `.parquet` bytes, restore the JSONL mtime. `_parse_jsonl` returns the overwritten rows and emits no `JSONL_CORRUPTION`. Not executed. | Med | 86 | Call `projection_status(path, strict=True)` for this branch, and compare a hash of the projection recorded at build time. |
| 4 | `src/replay/replay_memory_engine.py:327-331` | `rglob("opportunities.jsonl")` stops once `len(found) >= _RP["memory_found_max"]`. On the active config that value is `200` (`configs/production/v2_htfcrt_2026_08.json` `replay_params.memory_found_max`). The walk order is the filesystem order. The function returns that prefix and the caller logs the file count. | The cap is explicit in the result (a count of files omitted), and the kept set is a defined order. | 201 `opportunities.jsonl` files under the directory. One file is never parsed. Which one depends on directory order. Not executed. | Low | 84 | Sort the paths, and log when the cap stops the walk. |

Need to see: none. Resolved by read: `?.sha256[2]` is `hashlib.sha256` in `_sha256` (`parquet_store.py:102-110`). The manifest stores `mtime_ns` with `json` via `_fingerprint` (`:500`), so the integer survives a Python round-trip. `iter_jsonl` (`jsonl_writer.py:66-67`) drops a corrupt line with a debug log and no integrity event. `_record_from` lets `TypeError` out (`replay_memory_engine.py:366` and `:375`); that abort is owned by packet C-0228.

```python
def test_parse_jsonl_does_not_repeat_rows_when_projection_fails_mid_stream(tmp_path, monkeypatch):
    from replay.replay_memory_engine import ReplayMemoryEngine
    from utils import parquet_store

    src = tmp_path / "opportunities.jsonl"
    src.write_text(
        '{"timestamp":"2026-08-20T00:00:00","direction":"long","rr_achieved":1.0,"features":{"a":1}}\n',
        encoding="utf-8",
    )
    real = parquet_store.iter_records

    def boom(path, **kwargs):
        yield {"timestamp": "2026-08-20T00:00:00", "direction": "long", "rr_achieved": 1.0, "features": {"a": 1}}
        raise RuntimeError("projection batch failed")

    monkeypatch.setattr(parquet_store, "projection_status", lambda *a, **k: parquet_store.FRESH)
    monkeypatch.setattr(parquet_store, "iter_records", boom)
    engine = ReplayMemoryEngine(opportunities_dir=str(tmp_path))
    records = engine._parse_jsonl(src, now_ts=1_800_000_000.0)
    assert len(records) == 1
```

This fails on current code once `iter_records` yields and then falls through to JSONL: the same row is appended twice. The monkeypatch above stands in for that fallback; the production path is `parquet_store.py:615-624`. Not executed.

## PACKET C-0147

F-012 is already recorded and is not restated. `docs/topics/replay-memory.md` already records the raw-versus-weighted fallback centroid as a deferred advisory mismatch. That item is not repeated here.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/replay/replay_memory_engine.py:502-518` | The nearest-center loop reads `center`, else `centroid`, and requires `zone_id`. The constructor default registry is `models/zone_registry.json` (`:159`). That file is `schema_version` `v2_gaussian` and each zone has `id` (`"zone_0"` … `"zone_7"`) and `mu`. It has no `center`, `centroid`, or `zone_id`. Every zone is skipped. `best_id` stays `0`. `_zone_cluster_id` (`:466-469`) already parses `id` for this schema, and `_assign_cluster` does not call it. `feature_weights` in that file are all `1.0` (38 values), so the weighting branch is an identity on this file. | A `v2_gaussian` zone is scored against `mu`, and its cluster id is the trailing integer of `id`, the same id `_zone_cluster_id` returns. | Registry `{"schema_version":"v2_gaussian","feature_order":["close"],"feature_weights":[1.0],"zones":[{"id":"zone_7","mu":[0.0]}]}` and features `{"close": 0.0}`. `_assign_cluster` returns `0`. Not executed. The on-disk default file has the same key shape. | High | 96 | Resolve the center from `center` / `centroid` / `mu` and the id through `_zone_cluster_id`. Keep the `zone_v1` `zone_id` + `center` path the assign tests already cover. |
| 2 | `src/replay/replay_memory_engine.py:494-496` | A name in `feature_order` that is absent from the record is stored as `0.0`, then the distance is computed. `discover_zones._vector_from_record` (`scripts/research/discover_zones.py:76-77`) drops a record that lacks any trained name, so that point was never in the K-Means. | An incomplete feature dict is rejected, the same way the producer rejects it. | `feature_order` `["close","atr"]`, one zone center `[2600.0, 1.0]`, features `{"atr": 1.0}`. The query point is `[0.0, 1.0]` and can win a zone whose center is near the origin on `close`. Not executed. | Med | 84 | Return `0` only for an empty registry. Skip the record when a required name is missing. |
| 3 | `src/utils/registry_refresh.py:71-75` | `mark_loaded` swallows `OSError` and leaves `_first_check` true. `query` calls `mark_loaded` after the first `_load` (`replay_memory_engine.py:204-206`). The next `needs_reload` (`registry_refresh.py:56-59`) treats the first successful `stat` as the initial latch and returns `False`. A registry that appears after that first load is adopted only after a later mtime increase. | A failed latch leaves the watcher able to report the file’s first appearance. | Start with the registry path absent, load once, then create the file. The following `query` does not reload. Not executed. | Med | 88 | On `OSError`, leave a distinct “never latched” state. `needs_reload` returns `True` the first time `stat` succeeds after a failed `mark_loaded`. |
| 4 | `src/replay/replay_memory_engine.py:513-514` | Distance uses `n = min(len(vec), len(center))` and ignores the tail. A shorter center that matches the prefix has distance `0` and wins. | The center is scored only when its length equals `feature_order`. A short center is skipped. | Vector `[0.0, 100.0]`, zone A center `[0.0]`, zone B center `[0.0, 100.0]`. Zone A wins with distance `0`. Not executed. | Low | 90 | `continue` when `len(center) != len(vec)`. |
| 5 | `src/replay/replay_memory_engine.py:550-556` | When the zone has no `centroid` (the `v2_gaussian` file stores `mu`), the fallback mean divides by `cs.n_samples` even for records that lack index `i`. Those records contribute `0` to the sum. The width of the mean is `len(recs[0].features)`. | Each index is divided by the number of records that contained it, and the width is the union of the lengths. | Two records, features `[0.0, 10.0]` and `[0.0]`. Component 1 of the centroid is `5.0`. Not executed. | Low | 92 | Divide by the count of records with `i < len(r.features)`. |

Need to see: none. Resolved by read: `_zone_cluster_id` is a `@staticmethod` (`:451`), so the `self._zone_cluster_id(z, sv)` call matches its signature. `models/replay/zone_registry_BNBUSDT.json` is `zone_v1` with `zone_id` and `center`, which this loop does read. Active `cognitive_layer` is `enabled: false` and has no registry path (`v2_htfcrt_2026_08.json:417-419`). `engine_runner.feature_cluster_similarity_registry_path` points at `models/zone_registry_v4_2026_07.json` (`id` + `mu`, `schema_version` `v4_gaussian`), and `ReplayMemoryEngine` is constructed from `cognitive_layer`, so that v4 file is not the object loaded on the active section. `_empty_result` and the empty-vector branch of `_centroid_similarity` both use `_RP["memory_neutral"]`, which is `0.5` on the active config.

```python
def test_assign_cluster_reads_v2_gaussian_mu_and_id():
    from replay.replay_memory_engine import ReplayMemoryEngine
    eng = ReplayMemoryEngine(opportunities_dir="logs")
    eng._zone_registry = {
        "schema_version": "v2_gaussian",
        "feature_order": ["close"],
        "feature_weights": [1.0],
        "zones": [{"id": "zone_7", "mu": [0.0]}],
    }
    assert eng._assign_cluster({"close": 0.0}) == 7
```

This fails on current code: the zone is skipped and the return value is `0`. Not executed.

## PACKET C-0228

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/parquet_store.py:615-624` | Decoded rows are yielded inside the `try`. An exception from a later batch or from `_decode_row` (`json.loads` at `:576`) is caught, and `_iter_jsonl_projected` then yields every JSONL object as well. The caller already holds the Parquet prefix. | The exception aborts the projection iterator before any row is published, then the JSONL iterator is the only source. | Two-row JSONL, projection yields row 1, `_decode_row` raises on row 2. The consumer receives row 1, then row 1 again, then row 2. Not executed. | High | 93 | Buffer the projection, or iterate it in a generator that is abandoned on failure, and only then yield the JSONL fallback. |
| 2 | `src/replay/replay_memory_engine.py:366` and `:375` | `float(rec["rr_achieved"])` and `features_dict.values()` sit in `except (KeyError, ValueError)`. `float(None)` and a non-dict JSON value raise `TypeError` or `AttributeError`. Those leave `_parse_jsonl`. `_load` (`:290-293`) then skips the whole file. The comment at `:336-338` says a shape reject returns `None` and only a JSON parse error is corruption. | A null number, a non-object line, or a non-dict `features` value returns `None` for that line. Earlier valid lines in the file are kept. | Two lines: a valid opportunity, then `{"features":{"a":1},"direction":"long","rr_achieved":null}`. `_parse_jsonl` raises `TypeError`. The valid line is not returned. Not executed. | High | 96 | Catch `TypeError` and `AttributeError` in the same handler as `KeyError` and `ValueError`. Require `isinstance(rec, dict)` and `isinstance(features_dict, dict)` before the numeric casts. |
| 3 | `src/replay/replay_memory_engine.py:437-449` | A timestamp that matches none of the three formats returns `0.0`. An empty string returns `0.0` at `:439-440`. `_record_from` (`:354-356`) drops a record only when age is greater than `staleness_threshold * 2`. Age `0` is kept. `query` (`:224`) then gives that record decay weight `exp(0)`, the maximum weight. | An unparseable timestamp is rejected, or it carries an age that fails the staleness cap. | `timestamp` `"not-a-date"`, `staleness_threshold_days` `30`. The record is stored with `age_days == 0.0`. Not executed. | Med | 91 | Return a sentinel from `_age_days` on parse failure and have `_record_from` return `None`. |
| 4 | `src/replay/replay_memory_engine.py:444` | `ts_str[:19]` is parsed as naive wall time and then labeled UTC with `replace(tzinfo=timezone.utc)`. A numeric offset past index 19 is discarded. | The offset is applied, and the instant is converted to UTC before the age subtraction. | `"2026-01-01T00:00:00+05:30"` is parsed as `2026-01-01 00:00:00+00:00`. The age is 5.5 hours too large. Not executed. | Low | 86 | Parse with `datetime.fromisoformat` and convert to UTC. |
| 5 | `src/utils/jsonl_writer.py:64-67` | `iter_jsonl` skips `JSONDecodeError` with a debug log. `iter_records` uses that iterator for every non-`FRESH` status and for the projection failure path (`:613`, `:624`). Line numbers and `JSONL_CORRUPTION` are not emitted there. `_parse_jsonl`’s fast path has already declined to do that accounting. | The fallback reader reports the same corruption events as the raw-line loop in `_parse_jsonl`. | One corrupt line under a `FRESH` projection that then raises before any yield. The line is omitted and no integrity event is written. Not executed. | Med | 88 | Share `_parse_jsonl`’s line loop, or pass a callback into `iter_jsonl` that emits `JSONL_CORRUPTION`. |

Need to see: none. Resolved by read: `now_ts` is `time.time()` at `_load` (`:286`), in unix seconds, which matches `datetime.timestamp()`. `projection_status` is size and mtime unless `strict=True`.

```python
def test_iter_records_discards_a_partial_projection(tmp_path, monkeypatch):
    from utils import parquet_store as ps
    src = tmp_path / "opportunities.jsonl"
    src.write_text('{"a": 1}\n{"a": 2}\n', encoding="utf-8")
    monkeypatch.setattr(ps, "projection_status", lambda *a, **k: ps.FRESH)
    monkeypatch.setattr(ps, "_load_manifest", lambda src: {"columns": {"a": {"policy": "scalar"}}})

    class _Batch:
        def to_pylist(self):
            return [{"a": 1}]

    class _DS:
        def to_batches(self, columns=None):
            yield _Batch()
            raise RuntimeError("second batch")

    monkeypatch.setattr(ps, "ds", type("M", (), {"dataset": staticmethod(lambda *a, **k: _DS())})())
    monkeypatch.setattr(ps, "_physical_columns", lambda plan, keys: ["a"])
    monkeypatch.setattr(ps, "_decode_row", lambda row, plan, keys: dict(row))
    assert list(ps.iter_records(src)) == [{"a": 1}, {"a": 2}]
```

This fails on current code: the result is `[{"a": 1}, {"a": 1}, {"a": 2}]`. Not executed.

```python
def test_null_rr_keeps_the_earlier_valid_line(tmp_path):
    from replay.replay_memory_engine import ReplayMemoryEngine
    src = tmp_path / "opportunities.jsonl"
    src.write_text(
        '{"timestamp":"2026-08-20T00:00:00","direction":"long","rr_achieved":1.5,"features":{"a":1}}\n'
        '{"timestamp":"2026-08-20T00:15:00","direction":"long","rr_achieved":null,"features":{"a":1}}\n',
        encoding="utf-8",
    )
    engine = ReplayMemoryEngine(opportunities_dir=str(tmp_path))
    records = engine._parse_jsonl(src, now_ts=1_800_000_000.0)
    assert len(records) == 1
```

This fails on current code: `float(None)` raises `TypeError` and the function does not return the first record. Not executed.

## PACKET C-0230

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/replay/replay_memory_engine.py:259-264` and `:216-218` | `get_replay_features` copies win rate, mean R, stability, and density from `query`. `query` returns `_empty_result` when `n_samples < min_cluster_samples` (default `5`, `:44`). The same call then fills drawdown, failure frequency, trap frequency, transition, and entropy from the raw cluster, including clusters below that floor. The docstring at `:257` says failure returns neutral defaults. On an empty cluster, drawdown, trap, and transition are `0.0` while win rate and failure frequency use `memory_neutral` (`0.5` on the active config) and entropy returns `1.0` (`:596`). | One sample floor governs every field in the dict. Below the floor, every field is the neutral default for that field. | One record, `rr_achieved=-2`, `outcome="SL_HIT"`, `min_cluster_samples=5`. The dict has `historical_winrate` `0.5` and `failure_frequency` `1.0`, with `historical_drawdown` `2.0`. Not executed. | Med | 90 | If `query` returns reason `insufficient_samples`, fill the other five fields from the same neutral table. |
| 2 | `src/replay/replay_memory_engine.py:570-575` | `historical_drawdown` is the mean of the absolute values of negative `rr_achieved`. Record order is the load order. An empty negative set returns `0.0`. | The field’s contract states the formula. A path drawdown would be the peak-to-trough of cumulative R after sorting by timestamp. | R values `+10`, `-1`, `-1`. The function returns `1.0`. A cumulative path falls by `2` from the peak. Not executed. | Low | 84 | Name the published field `mean_loss_magnitude`, or compute the peak-to-trough on time-ordered cumulative R and document that formula. |
| 3 | `src/replay/replay_memory_engine.py:587-591` | `_transition_probability` is the share of records whose `outcome` equals `"TIMEOUT"`. | The name is backed by a transition rate between states, or the field is named for the TIMEOUT share. | Two records, outcomes `TIMEOUT` and `TP_HIT`. The function returns `0.5`. Not executed. | Low | 90 | Rename the output key to `timeout_frequency`, matching `_failure_frequency`. |
| 4 | `src/utils/registry_refresh.py:56-63` | The first successful `needs_reload` after construction returns `False` and stores `st_mtime`. `mark_loaded` does not clear `_first_check` when the file was missing (`:74-75`). That first successful check consumes the appearance of the file. | The first mtime observed after a failed load returns `True` so `query` reloads (`replay_memory_engine.py:207-213`). | Registry absent at the first `query`, file created before the second `query`. `needs_reload` returns `False`. Not executed. | Med | 88 | Return `True` when `_last_mtime` was never set and `stat` now succeeds. |

Need to see: none. Resolved by read: `query([], cluster_id)` makes `_centroid_similarity` take the empty-vector branch (`:562-563`). `get_replay_features` does not return `similarity_score`, so that constant stays inside `query`. Active `replay_params.memory_neutral` is `0.5`.

No High issues.

## PACKET C-0123

The packet shows literal thresholds `0.10` and `0.5`. The source reads `_LR["overfit_winrate_drop"]` and `_LR["filter_quality_positive"]` (`evaluator.py:56` and `:72`). On the active config both are `0.1` and `0.5` (`v2_htfcrt_2026_08.json`). `ModeResult.win_rate` is `wins / trades` (`forward_tester.py:35-36`).

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/llm_research/evaluator.py:137-143` and `:70` | `_estimate_wins_in_filtered` returns `int(removed * baseline.win_rate)`. That is the winner count under the inline comment. The docstring calls it the loser count, and `evaluate` stores it as `estimated_bad_trades_removed`. | The field `estimated_bad_trades_removed` is the estimated loser count, `removed - removed * win_rate`, matching the docstring. | Baseline 10 trades, 2 wins (`win_rate` `0.2`), hybrid 0 trades. The field is `2`. The loser count under that win rate is `8`. Not executed. | High | 90 | Store `removed - int(removed * baseline.win_rate)` in `estimated_bad_trades_removed`. Keep the winner count under a separate key if the inline comment still needs it. |
| 2 | `src/llm_research/evaluator.py:126-134` and `:72` | `removed_wins` is unused. `removed == 0` returns `1.0`. `hybrid.win_rate >= baseline.win_rate` returns `1.0`. Otherwise the score is `hybrid.win_rate / max(baseline.win_rate, 0.01)`. The docstring says `1.0` means only losers were removed and `0.0` means only winners were removed. A negative `removed` (hybrid has more trades) also falls through to `1.0` when the hybrid win rate is higher. The verdict is `POSITIVE` when the score is above `0.5`. | The score is `1 - removed_wins / removed` when `removed > 0`, and a defined neutral when `removed <= 0`. | Baseline 100 trades, 50 wins. Hybrid 90 trades, 40 wins. `removed_wins` is `10`. The docstring score is `0.0`. The function returns `0.444... / 0.5 = 0.888...`, and the verdict is `POSITIVE`. Not executed. | High | 95 | Use `removed_wins`. Return `max(0.0, 1.0 - removed_wins / removed)` for a positive `removed`. Return a neutral score when `removed <= 0`, and require `removed > 0` before the verdict can be `POSITIVE`. |
| 3 | `src/llm_research/evaluator.py:87-99` | `keep_policy` is true when hybrid PnL exceeds baseline PnL and the overfitting verdict is anything other than `OVERFIT`. With `train_metrics` omitted, the verdict stays `UNKNOWN` (`:47`) and the check passes. `next_step` is then `"Deploy hybrid mode to production shadow test"`. `preferred_mode` can still be `POLICY` when policy PnL is the maximum (`:146-153`). The deploy sentence names hybrid. | `UNKNOWN` withholds `keep_policy`. The deploy sentence names `preferred_mode`. | No `train_metrics`, baseline PnL `1`, hybrid PnL `2`, policy PnL `10`. `keep_policy` is true, `preferred_mode` is `POLICY`, and `next_step` says to deploy hybrid. Not executed. | Med | 88 | Require `overfitting["verdict"] == "CLEAN"`. Set `next_step` from `preferred_mode`. |
| 4 | `src/llm_research/evaluator.py:156-158` | The summary log formats PnL with `%.0f`. A non-zero PnL inside `(-0.5, 0.5)` is logged as `0`. The JSON file keeps the full float. | The log shows the same magnitude the JSON stores, to a fixed decimal. | `baseline_pnl` `0.4` is logged as `0`. Not executed. | Low | 95 | Format with `%.4f`. |

Need to see: a caller that supplies `train_metrics`. `ResearchEvaluator.evaluate` has no call site under `src/`. The unit of `train_metrics["win_rate"]` is therefore unverified against a producer. `ModeResult.win_rate` itself is a fraction in `[0, 1]`.

```python
def test_estimated_bad_trades_removed_counts_losers():
    from llm_research.evaluator import ResearchEvaluator
    from llm_research.forward_tester import ForwardTestReport, ModeResult
    baseline = ModeResult(mode="BASELINE", trades=10, wins=2, total_pnl=1)
    hybrid = ModeResult(mode="HYBRID", trades=0, wins=0, total_pnl=0)
    policy = ModeResult(mode="POLICY", trades=0, total_pnl=0)
    report = ForwardTestReport(baseline=baseline, policy=policy, hybrid=hybrid)
    field = ResearchEvaluator.evaluate(report)["contribution"]["filter_contribution"]["estimated_bad_trades_removed"]
    assert field == 8
```

This fails on current code: the field is `2`. Not executed.

```python
def test_filter_quality_is_zero_when_only_winners_are_removed():
    from llm_research.evaluator import _filter_quality_score
    from llm_research.forward_tester import ModeResult
    baseline = ModeResult(mode="BASELINE", trades=100, wins=50)
    hybrid = ModeResult(mode="HYBRID", trades=90, wins=40)
    assert _filter_quality_score(baseline, hybrid, removed=10, removed_wins=10) == 0.0
```

This fails on current code: the score is `40/90 / 0.5`. Not executed.

## PACKET C-0124

`ModeResult.win_rate` is `wins / trades`, and `0` when `trades` is `0` (`forward_tester.py:35-36`). `expectancy` uses the same zero guard (`:39-40`).

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/llm_research/forward_tester.py:43-45` | `profit_density` divides by `max(self.trades, 1)`. With `trades == 0` the denominator is `1`, so the value is `total_pnl`. `expectancy` is `0.0` in that state. | Both per-trade ratios are `0.0` when `trades` is `0`. | `ModeResult(mode="BASELINE", trades=0, total_pnl=5.0)`. `profit_density` is `5.0` and `expectancy` is `0.0`. Not executed. | Low | 95 | Use the same guard as `expectancy`: return `0.0` when `trades` is `0`. |
| 2 | `src/llm_research/forward_tester.py:77-79` | `hybrid_best_pnl` is true when hybrid PnL equals the max of the three. A three-way tie, or a tie with baseline, is reported as hybrid-best. | The flag is true when hybrid is the unique maximum. A tie is a separate value. | All three `total_pnl` values are `0`. `hybrid_best_pnl` is true. Not executed. | Low | 94 | Compare with a strict greater-than against both other modes. |
| 3 | `src/llm_research/forward_tester.py:72` and `:73-88` | The docstring says the method returns generalization, overfitting, and contribution. The dict has win-rate, PnL, trade-count, and filter-count fields. It has no overfitting verdict. | The docstring names the keys that are present, and overfitting stays on `ResearchEvaluator.evaluate`. | `to_dict()["analysis"]` has no overfitting entry. Not executed. | Low | 96 | Change the docstring to the keys the dict contains. |

Need to see: none. Resolved by read: `run_forward_test` records a hybrid trade only when the engine and the policy both fire (`:188`), and a baseline trade when the engine fires (`:162`). For a report built by that function, `baseline.trades - hybrid.trades` is `>= 0`. `_record_trade` (`:253-256`) counts `pnl > 0` as a win and every other PnL, including `0`, as a loss. `to_dict` stores `ModeResult.__dict__`, which includes `wins` and `trades`; `win_rate` is a property and can be rebuilt from those two fields.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
