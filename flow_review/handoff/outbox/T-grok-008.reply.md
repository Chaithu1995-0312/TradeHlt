I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet file continues past the first seven reviews. I'll read the rest and check the source only where a claim depends on code that was not in the packet.## PACKET C-0020

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/log_query.py:231-244` | The first `trade_index` row whose `trade_id` matches is the end of the search. After the offset read and a full read of that one `log_path`, `get_trade` returns `None`. Later index rows and `_scan_fusion_paths` are skipped. The function docstring at `log_query.py:221-222` says an index miss or a seek miss falls through to a one-level scan of every fusion file. The module contract (`log_query.py:11-12`) names `logs/run_{RUN_ID}/{instr}/{instr}_fusion.jsonl` as the primary source. | A miss inside the indexed file continues to any later index row and then to the fusion scan. Return `None` only after that scan also misses. | Index line 1: `{"trade_id":"T1","log_path":"logs/run_old/XAUUSD/XAUUSD_fusion.jsonl","offset":0}` and that file has no `ENTRY` for `T1`. Index line 2, or `logs/run_new/XAUUSD/XAUUSD_fusion.jsonl`, has `{"event":"ENTRY","trade_id":"T1",...}`. `get_trade("T1")` returns `None`. `_log_get_trade` then returns `{"status":"not_found","trade_id":"T1"}`. | Med | 86 | On a per-file miss, `continue` the index loop. Run the fusion scan only after every matching index row misses. |
| 2 | `src/agent/log_query.py:235` | `offset = int(idx_rec.get("offset", 0))` runs before any guard. A present `null` or a non-numeric string raises `TypeError` or `ValueError`. The module contract (`log_query.py:25`) says every public function returns `None` on a miss and never raises. `_log_get_trade` does not catch that exception. | A bad offset degrades to a full read of that file, the same way a failed `seek` already does. | `{"trade_id":"T1","log_path":"logs/run_A/XAUUSD/XAUUSD_fusion.jsonl","offset":null}` | Low | 93 | Treat a failed `int()` as offset `0`, or skip that index row. |

Need to see:
- Resolved by read: `_log_get_trade` (`log_query_mode.py:58-64`) returns the `ENTRY` dict on a hit and `{"status":"not_found"}` on `None`. `write=False` is set on the decorator at `log_query_mode.py:50-57`. `TradeLogger.log_entry` (`trade_logger.py:144-162`) writes `event`, `trade_id`, and top-level `instrument`. `write_trade_index` (`log_index_writer.py:102-134`) has no call site in `*.py`, so finding 1 is live only when an index row is already on disk. Not filed as a second defect.
- Text-mode `seek` of a raw byte offset (`log_query.py:80-90`) is outside the contract of `TextIOWrapper.seek`. `get_trade` then full-scans that same file (`log_query.py:241-243`), so a bad cookie is covered for this caller. Not filed. Execution of `seek` was not run.
- Packet paste numbers `get_trade` at 207-247. The current function is at 212-252. Same control flow. The cap in `query` is the config key in source; that is C-0021.

High issues: none.

## PACKET C-0021

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/log_query.py:336-339` | With `run_id` set, a record is kept only when `record["_ctx"]["run_id"]` equals that id. A missing `_ctx` becomes `{}`, so the record is dropped. `TradeLogger.log_entry` writes the flat `ENTRY` and `_write` does not add `_ctx` (`trade_logger.py:217-223`). `build_log_context` is never called from that writer. Path selection can still open `logs/run_{run_id}/{instr}/{instr}_fusion.jsonl` through `_scan_fusion_paths`, and the post-filter then discards every row. `query(instrument=..., run_id=...)` takes the same drop. | `run_id` returns the `ENTRY` rows for that run. A file already chosen from `logs/run_{run_id}/` keeps rows that have no `_ctx`. A present `_ctx.run_id` that disagrees still drops the row. | `logs/run_ABC/XAUUSD/XAUUSD_fusion.jsonl` contains `{"event":"ENTRY","trade_id":"T1","instrument":"XAUUSD","timestamp":"2026-10-24T00:00:00+00:00"}`. `query(run_id="ABC")` returns `[]`. | High | 94 | If `_ctx` is absent, keep the row when the path is already run-scoped. If `_ctx.run_id` is present, require it to match. Also accept a top-level `run_id`. |
| 2 | `src/agent/log_query.py:325-327` and `:344-346` | Collection stops at `limit` in `_scan_fusion_paths` order (`glob("run_*")`, then file order). The timestamp sort runs only on that prefix. Later files are never read. The docstring (`log_query.py:269-274` and the module line at `:18`) says the no-filter query is the most recent `limit` `ENTRY` rows across runs. | Read the candidate files, then sort by timestamp and cap. The early stop can apply only after that ordering, or the walk has to be newest-file first and still cover every file that could hold a newer row. | `run_old/..._fusion.jsonl` is first in the glob and holds 50 old `ENTRY` rows. `run_new/..._fusion.jsonl` holds 10 `ENTRY` rows from today. `query(limit=50)` returns the 50 old rows. | Med | 92 | Sort paths by the newest timestamp, or collect identity keys first and keep a bounded newest-N heap. |

Need to see:
- Resolved by read: `write_run_index` and `write_instrument_index` (`log_index_writer.py:60-99`) also have no call sites. `get_run` / `get_instrument` therefore miss, and `query` uses `_scan_fusion_paths` (`log_query.py:317-319`). That scan is what makes finding 1 bind. `BacktestRunner` creates the fusion path at `backtest_v2.py:2717-2719`.
- `query(trade_id=...)` delegates to `get_trade` and ignores `instrument` / `run_id` (`log_query.py:287-289`). The docstring calls that the most-specific branch. Not filed.
- `get_instrument` returns index hits without a scan when any row matches (`log_query.py:186-192`). Its docstring limits the scan to an empty index. Not filed.
- Active config `v2_htfcrt_2026_08` sets `agent_tooling.log_query_limit_max` to `500` (`v2_htfcrt_2026_08.json:178`). Source line 285 reads that key. The packet paste shows the literal `500`. Same cap. Not filed.
- `TradeLogger._now_iso` returns `datetime.isoformat()` strings, so the sort key is one type for that producer. A mixed str/int `timestamp` would raise in `list.sort`. No second fusion `ENTRY` writer was in the files read. Not filed. `query()` was not executed.

```python
def test_query_run_id_returns_flat_entry(tmp_path, monkeypatch):
    import json
    from agent import log_query

    run = tmp_path / "logs" / "run_ABC" / "XAUUSD"
    run.mkdir(parents=True)
    rec = {
        "event": "ENTRY",
        "trade_id": "T1",
        "instrument": "XAUUSD",
        "timestamp": "2026-10-24T00:00:00+00:00",
    }
    (run / "XAUUSD_fusion.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")
    monkeypatch.setattr(log_query, "_LOGS_DIR", tmp_path / "logs")
    monkeypatch.setattr(log_query, "_RUN_INDEX_PATH", tmp_path / "no_run.jsonl")
    monkeypatch.setattr(log_query, "_INSTRUMENT_INDEX_PATH", tmp_path / "no_inst.jsonl")
    monkeypatch.setattr(log_query, "_TRADE_INDEX_PATH", tmp_path / "no_trade.jsonl")

    assert log_query.query(run_id="ABC") == [rec]
```

This fails on current code: `query(run_id="ABC")` returns `[]` because `_ctx.run_id` is absent.

## PACKET C-0022

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/modes/ops_mode.py:250-269` | `instrument` is uppercased and spliced into `results/incidents/{slug}_{inst}.json`, then joined with `_REPO`. Separators and `..` stay in the string. `write_text` follows them. The `.md` sibling uses the same relative path. The module contract says this tool writes `results/incidents/{ts}_{instrument}.json` and never mutates production configs. `Executor._path_allowed` (`executor.py:27-35`) allows any arg that starts with `results/`. | The written file stays inside `results/incidents/` after the path is resolved. Reject an instrument that contains a separator or `..`. | `instrument="results/../../../configs/production/evil"`. The guard sees a `results/` prefix and allows the call. The join resolves outside `results/incidents/`. On Windows, `.upper()` still lands in the production config directory because that directory compare is case-insensitive. The write itself was not executed. | High | 86 | Build the name from a sanitized label. `resolve()` the destination and require it to stay under `_REPO / "results" / "incidents"`. |
| 2 | `src/agent/modes/ops_mode.py:93-99` | When no tail row contains the instrument, `filtered or rows[-min(5, len(rows)):]` substitutes the last unfiltered rows. `instrument` in the return value is still the requested symbol, and `trade_like_signals` counts those rows. | An instrument filter that matches nothing yields an empty sample and a count of 0 for that log. | `instrument="XAUUSD"` and the last 40 lines of `logs/collector.jsonl` mention only `BNBUSDT`. The snapshot reports `instrument="XAUUSD"` with BNB rows and a positive `trade_like_signals`. | Med | 95 | Assign `rows = filtered` and keep the empty list. |
| 3 | `src/agent/modes/ops_mode.py:205-228` | `instrument` is copied into the return dict and is not used to choose the file. The newest `docs/governance/crt_fail_reason*.json` is always loaded. The only writer (`crt_fail_reason_diagnostic.py:38-40` and `:105`) hardcodes `XAUUSD` and one filename, `crt_fail_reason_diagnostic-2026-07-14.json`. The tool schema describes `instrument` as an optional filter (`ops_mode.py:185-187`). | The artifact is selected or filtered by the requested instrument. The response labels the artifact with the instrument the file is about. | `instrument="BNBUSDT"` while that XAUUSD diagnostic is the newest match. The payload is the XAUUSD report and the response says `"instrument": "BNBUSDT"`. | Med | 90 | Match the instrument in the filename or inside the payload. Omit `instrument` when the file is not scoped to it. |
| 4 | `src/agent/modes/ops_mode.py:100-107` | `trade_like_signals` counts only `sample`, and `sample` is `rows[-5:]`. `count` can be the full tail (`n` up to `throughput_max_n`, 200 on the active config). | The signal count covers the same rows the tail kept, or the field is named as a 5-row sample count. | `n=40` and all 40 tail rows contain `"trade"`. Each log adds 5, so three logs add 15. | Low | 93 | Count the filtered tail, and keep the 5-row sample for display only. |
| 5 | `src/agent/modes/ops_mode.py:80-87` | `results_hits` keeps the first `results_hits_max` name matches from `rglob` (15 on the active config) and stops. Order is directory walk order. The tool contract is a snapshot of recent run signals (`ops_mode.py:4-5`). | Prefer the newest summary, metric, report, and checkpoint files, then cap. | Fifteen old `*summary*.json` files appear first in the walk. A newer `XAUUSD_summary.json` later in the tree is omitted. | Low | 84 | Collect matches, sort by `st_mtime`, then cap. |

Need to see:
- Resolved by read: these five functions do not call each other. The packet's `_throughput_snapshot -> _funnel_diagnose -> _fail_reasons -> _incident_pack` edges are inferred. `_tail_jsonl` is the only callee of the snapshot.
- Active `v2_htfcrt_2026_08` `agent_tooling` values are `throughput_min_n=5`, `throughput_default_n=40`, `throughput_max_n=200`, `results_hits_max=15`, `ops_subprocess_timeout_s=120` (`v2_htfcrt_2026_08.json:201-205`). Source reads those keys. The packet shows the same literals. The timeout error string still says `120s` (`ops_mode.py:167`). It matches this config. Not filed.
- `ops.incident_pack` is `write=True` (`ops_mode.py:232-241`). Confirm is the executor's `confirmed` argument (`executor.py:88-96`), which `agent_core` sets from `y/N`. Not filed as a missing check inside the handler.
- Path resolution of finding 1 was not executed.

```python
def test_incident_pack_stays_under_results_incidents(tmp_path, monkeypatch):
    import agent.modes.ops_mode as ops

    monkeypatch.setattr(ops, "_REPO", tmp_path)
    monkeypatch.setattr(ops, "_now_slug", lambda: "20261024T000000Z")
    ops._incident_pack(instrument="results/../../../configs/production/evil")
    written = list(tmp_path.rglob("*.json"))
    assert written
    root = (tmp_path / "results" / "incidents").resolve()
    for path in written:
        assert path.resolve().is_relative_to(root)
```

This fails on current code: the json file resolves outside `results/incidents/`.

## PACKET C-0025

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/plan_compiler.py:150` and `:162-163` | An unknown `intent_key` returns the module global `_ASK_PLAN`. A later mutation of that object is the next unknown plan. The success branch copies each `ToolStep` and its `default_args` (`plan_compiler.py:164-169`). The docstring on `build` says steps are fresh copies so `default_args` cannot leak between calls. | Each unknown lookup returns a new `Plan(intent_key="ask_user", steps=[])`. | `p = PlanCompiler.build("no_such_intent")`, then `p.steps.append(ToolStep("backtest.run_v2"))`. `PlanCompiler.build("also_unknown").steps` has that step, and `p is PlanCompiler.build("third")`. | Low | 90 | `return Plan(intent_key="ask_user", steps=[])`. |

Need to see:
- Resolved by read: `@staticmethod` is present (`plan_compiler.py:154`). Every `PLAN_REGISTRY` entry in that file has at least one step. `PlanCompiler.filter` delegates to `Plan.filter` (`plan_compiler.py:172-175`). `agent_core.py:135-141` does not mutate the returned plan. An empty step list, including `ask_user`, becomes the reply "Nothing to execute after applying skip constraints." That message is the caller's. `build`'s docstring requires empty steps for an unknown key. Not filed.
- `Plan.filter` reuses the same `ToolStep` objects. `build` has already copied them off the registry. The current caller does not mutate `default_args` after filter. Not filed.
- F-079 is outside this code. Not re-reported.

High issues: none.

## PACKET C-0026

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/state.py:81-88` and `:69` | `_to_dict` stores `tool`, `args`, `outcome`, `latency_ms`, and `error`. `ToolCall.result` (`state.py:26`) is omitted. `load` rebuilds with `ToolCall(**tc)`, so `result` becomes `None`. `Executor.dispatch` appends a `ToolCall` that includes `result` (`executor.py:108-110`), and `AgentCore._reply` saves after every turn (`agent_core.py:281-284`). The module contract says the tool-call log is persisted. | A save/load round trip restores `result` with the other tool-call fields. | One turn runs a tool whose `ToolCall.result` is `{"status":"ok","count":1}`. After `save` and `load`, that call's `result` is `None` while `outcome` is still `"success"`. | Med | 92 | Add `"result": tc.result` to each saved tool call. `json.dump` already passes `default=str`. |
| 2 | `src/agent/state.py:17-19` | `_new_session_id` is `ses_` plus `int(time.time() * 1000)`. Two constructions in the same millisecond share one id. `save` writes `logs/agent_sessions/<session_id>.json`, so the second save replaces the first file. | The id is unique across constructions in the same millisecond and across processes. | Two `AgentState()` calls in the same millisecond. Both use `ses_<same ms>`. The later `save` overwrites the earlier session file. | Low | 88 | Append a process id and a counter, or use `uuid4`. |
| 3 | `src/agent/state.py:61-64` | `load` joins `session_dir / f"{session_id}.json"` with no check for `..` or a separator. The object then takes `session_id` from the file body, not from the argument. `cli.py:67-72` passes `--resume` through and catches only `FileNotFoundError`. The next `save` uses that body id. The module contract places the file at `logs/agent_sessions/<session_id>.json`. | The resume id and the stored id stay as a single path segment under `session_dir`. | `--resume ..\..\configs\production\v2_htfcrt_2026_08` reads that config JSON through the session join. A session file whose body says `"session_id": "../../configs/production/evil"` is accepted by `load("ses_1")`, and the next `save` writes outside `logs/agent_sessions/`. | Low | 87 | Reject a session id that is not a single safe segment. Keep the id taken from the resume argument. |

Need to see:
- Resolved by read: `confirmed` (`state.py:46-51`) is not called anywhere else in `*.py`. Nothing appends to `pending_confirmations`. The live write gate is `Executor.dispatch(..., confirmed=)` (`executor.py:88-96`). A persisted confirm flag would still count after reload, and today the list stays empty, so that path does not fire. Not filed.
- `save` (`state.py:53-57`) and `load` both open with the locale encoding. They match each other. Not filed.
- `ToolCall` fields are `tool`, `args`, `result`, `outcome`, `latency_ms`, `error`. The saved keys match the constructor except `result`. Finding 1 is that gap.

High issues: none.

## PACKET C-0027

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/tool_registry.py:63-76` | `mode` is accepted and never read. Every `REGISTRY` value is rendered, including write tools from other modes. The docstring says a given mode includes only the tools relevant to that mode. `ToolSpec` has no mode field (`tool_registry.py:21-28`). | `get_schema_text("ops")` renders the ops tools. `get_schema_text()` with `mode=None` can keep rendering the full registry. | After the mode modules are imported, `get_schema_text("ops")` still contains `promotion.promote_from_checkpoint` and `ops.incident_pack`. | Med | 97 | Filter on a mode tag stored on `ToolSpec`, or map mode to tool-name prefixes. Drop the parameter until that tag exists. |

Need to see:
- Resolved by read: `get_tool` (`tool_registry.py:57-60`) raises `KeyError` when the name is absent. That is a direct miss, not a silent tool. Not filed.
- The only in-repo call is `get_schema_text()` with no mode (`tests/test_agent_tool_registry.py:42`). The parameter is still part of the public function, and passing it changes nothing.
- `args_schema` values on the registrations read in this pass are dicts with `type` and `required`. A non-dict value would raise on `v.get`. No such registration was in the files read. Not filed.

High issues: none.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
