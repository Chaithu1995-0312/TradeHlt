I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file continues past the first six reviews. I'll read the rest before judging any of them.The batch is six packets, C-0221 through C-0226. I'll read the functions around the suspicious spots and check callers only where the packet leaves a gap.Reply printed here. No file was written. Runtime execution is unverified. Nothing in this batch was run.

## PACKET C-0221

No findings.

`build_log_context` returns the six keys named in its docstring, with `schema_version` set to `"v1"`. `phase` is stored as passed. The parameter text lists the caller's vocabulary. It does not require the function to reject other strings. No `src/` caller exists outside this module (search). Unreachable code is not a defect.

Need to see: none.

No High issues.

## PACKET C-0222

No findings.

`_append_index` swallows every exception. That matches its docstring ("Silent on any error") and the module rule that these indexes are fail-open and are not a source of truth. `trade_count` and the run/instrument `offset` are fixed at 0 in the same docstrings. `start_ts` is `time.gmtime()` with a literal `Z`. `log_query._iter_jsonl_from_offset` seeks only when `offset > 0`, so a stored 0 is a full scan of that file. No `src/` caller writes these indexes (search). The docstring names `BacktestRunner.__init__` and `TradeLogger.log_exit`. Those calls are absent. That is an unreached writer, not a logic error in the functions.

Need to see: none. `src/agent/log_query.py` `get_instrument`, `get_trade`, and `_iter_jsonl_from_offset` were read.

No High issues.

## PACKET C-0223

Runtime execution is unverified. F-101 is not re-reported.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/logging_config.py:261-266` | `trade_system` gets a `FileHandler` whose formatter is `BASE_FORMAT` (`logging_config.py:152`), which requires `%(flow_name)s`. This logger never receives `FlowLogFilter`. The comment at lines 237-240 says that missing attribute raises `KeyError` and the logging module drops the record. | Inject `flow_name` on this logger, or give this handler a format that uses only standard `LogRecord` fields. | `init_coin_logging("XAUUSD")` then `logging.getLogger("trade_system").info("hello")`. The line is not written. Not executed. No other `src/` module logs under the name `trade_system` (search); `identity/certify.py:84` only raises that logger to CRITICAL. | Med | 90 | Add a filter that sets `record.flow_name` before the handler, or use `"%(message)s"` as the engine handlers do at line 254. |
| 2 | `src/utils/logging_config.py:234` and `:209` | `DATE_FORMAT` is `"%Y-%m-%dT%H:%M:%SZ"` (`logging_config.py:153`). `logging.Formatter(BASE_FORMAT, DATE_FORMAT)` leaves `converter` at the stdlib default, `time.localtime`. The suffix `Z` is literal. Flow file lines and the console formatter therefore stamp local time and label it UTC. | Format with `time.gmtime`, which is what `crt_engine.py:64` and `llm_engine.py:30` already do for their JSON `t` field. | A host whose local zone is UTC+5, at 12:00:00 UTC, writes `17:00:00Z` on a flow line. Not executed. A host already set to UTC hides the shift. This process's zone was not read. | Med | 88 | Set `formatter.converter = time.gmtime` on both formatters. |
| 3 | `src/utils/logging_config.py:275-281` | `close_coin_logging` pops the symbol out of `_coin_file_handlers` before `flush` / `close` / `removeHandler`. Any exception from `flush` skips removal, and the `except` discards it. The registry no longer has the handler. | Remove the handler from the logger, then drop the registry entry. A failed flush stays visible. | A `FileHandler` whose `flush` raises `OSError`. After `close_coin_logging("XAUUSD")` the symbol is gone and the handler is still on the flow logger. Not executed. | Med | 90 | `removeHandler` first. Pop the registry entry only after the handlers are detached. Log the exception. |
| 4 | `src/utils/logging_config.py:227-246` | Idempotence is per symbol. A new symbol always `addHandler`s another `FileHandler` onto the same process-wide flow loggers. `trade_system` attaches a file only when that logger has no `FileHandler` yet (line 264), so a later symbol keeps the first symbol's file. | One coin's handlers are detached before the next coin's are attached. | `MultiInstrumentRunner.run_all` (`backtest_v2.py:4999-5009`) constructs `BacktestRunner`, which calls `init_coin_logging` at line 2570, then `run()`. `close_coin_logging` sits at line 4756. `backtest_v2.py` has no `finally` (search). If `run()` raises, the `except` at line 5007 continues to the next CSV and the next `init_coin_logging` stacks handlers. Later flow lines are written into both coins' directories. Not executed. | Med | 85 | At the start of `init_coin_logging`, close every other symbol still in `_coin_file_handlers`. Call `close_coin_logging` from a `finally` in `BacktestRunner.run`. |

Need to see: none. `SafeStreamHandler.emit` (`console_safe.py:41-58`) formats the record and does not set `flow_name`. Flow loggers get `FlowLogFilter` from `get_flow_logger` before the file handler is added, so their lines have the field. `engines/crt_engine.py:13` sets `propagate = False`, and `backtest_v2.py:91-92` imports `EngineRunner` (which imports that module) at import time, so the `crt_engine` branch at line 252 does attach. `llm_engine` has no `src/` importer, so its logger is still at the default `propagate=True` and line 252 skips it.

No High issues.

## PACKET C-0224

Runtime execution is unverified. F-101 is not re-reported.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/logging_config.py:290` | `logging.basicConfig(..., format=BASE_FORMAT)` installs a root format that requires `%(flow_name)s`. Root records do not carry that attribute. `get_flow_logger` sets `propagate = False`, so the flow loggers themselves avoid this handler. Every other logger that still propagates hits it. | Use a root format of ordinary `LogRecord` fields. Keep `BASE_FORMAT` on the flow handlers, which have `FlowLogFilter`. | `setup_logging()` then `logging.getLogger("data").warning("x")`. The warning is not emitted as a formatted line (`KeyError` inside `emit`, then `handleError`). Not executed. | Med | 91 | Pass `"%(asctime)s [%(levelname)s] %(name)s %(message)s"` to `basicConfig`. |
| 2 | `src/utils/logging_config.py:290` | `datefmt=DATE_FORMAT` ends in a literal `Z` while `Formatter` still converts with `time.localtime`. The same `DATE_FORMAT` is what `get_flow_logger` passes to `ColoredFlowFormatter` (line 209, read). | Convert with `time.gmtime` wherever the format string ends in `Z`. | Same UTC+5 case as C-0223: a 12:00 UTC warning is stamped `17:00:00Z`. Not executed. Hidden when the host zone is UTC. | Med | 88 | Set `converter = time.gmtime` on the root formatter and on the flow formatter. |

Need to see: none.

No High issues.

## PACKET C-0225

Runtime execution is unverified.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/parquet_store.py:197` | A list whose elements are all `int` (bool excluded) leaves `numeric_list_only` True. `policy()` at line 213, read, then returns `list_f64`. The scalar branch at lines 219-220 says coercing ints to floats is not round-trippable and chooses JSON instead. | An all-int list stays on a lossless policy, the same way an int scalar stays `int64`. | `probe.observe([1, 2])` then `probe.policy()` is `list_f64`. `_encode_chunk` stores `[1.0, 2.0]`. `_canonical` JSON for the source is `[1, 2]` and for the projection is `[1.0, 2.0]`. `compact_jsonl(..., verify=False)` is the default (`parquet_store.py:449`). Not executed. | Med | 88 | Record "all elements are ints" on the probe. `policy()` returns `_JSON` for that case. |

`_scalar_kind` classifies `bool` before `int`. `_diff` treats absence and explicit null as different, and `_normalize` (read, lines 630-640) folds non-finite floats before the comparison. `_order_violation` matches its docstring: it checks flatten groups with `key_order_stable` only.

Need to see: none. `policy`, `_build_plan`, `_normalize`, and `verify_projection` were read.

No High issues.

## PACKET C-0226

Runtime execution is unverified.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/parquet_store.py:373` | The `list_f64` branch stores `[float(x) for x in value]`. Ints become floats. Values above the 53-bit mantissa change. | Integer lists stay integers, or they never receive the `list_f64` policy (C-0225). | Plan `{"xs": {"policy": "list_f64"}}` and record `{"xs": [1, 2**60]}`. The stored list is floats, and `2**60` is not exact. `_canonical` then disagrees with the source. Not executed. Flattened int leaves do not take this path: `_kind_name` maps an int probe to `int64`, and `_encode_scalar` returns that int unchanged. | Med | 90 | Keep the JSON policy for integral lists. |
| 2 | `src/utils/parquet_store.py:373` | The same branch keeps NaN and Inf. `_encode_scalar` at lines 332-335 turns non-finite floats into `None` and says typed columns must not carry them. `list_f64` is a typed column (`pa.list_(pa.float64())` at line 307). `_normalize` maps NaN to `None` on both the source and the projection, so `verify_projection` can still return ok while the file holds NaN. | Apply the same finite check before the float is appended. | `{"xs": [float("nan"), float("inf")]}` under `list_f64`. The column receives NaN and Inf. A scalar field with `float("nan")` is stored as null. Not executed. Pyarrow's on-disk NaN behaviour was not run. The value appended in Python is the non-finite float. | Med | 84 | Append `None` when `not math.isfinite(float(x))`. |
| 3 | `src/utils/parquet_store.py:413` | Partition groups are keyed by `_sanitize` (`parquet_store.py:379-381`). That helper maps every character outside `[A-Za-z0-9._-]` to `_` and cuts at 96 characters. Two different values can share one `key=part/part-0.parquet` writer. The original value still goes into the column. | One directory per distinct partition value. | `partition_by="symbol"` with records `{"symbol": "XAU/USD"}` and `{"symbol": "XAU_USD"}`. Both land in `symbol=XAU_USD/part-0.parquet`. Not executed. `iter_records` reads the whole dataset and decodes the column, so a full read still shows both values. A reader that prunes by the directory name mixes them. | Low | 82 | Suffix the directory with a short hash of the raw value when the sanitized form collides. |

Unpartitioned layout is a file path. `projection_path` (`parquet_store.py:89-91`) is `src.with_suffix(".parquet")`, and `_writer_for` at line 399 opens that path when `_key is None`. That matches `layout: "file"` in `compact_jsonl`.

Need to see: none.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
