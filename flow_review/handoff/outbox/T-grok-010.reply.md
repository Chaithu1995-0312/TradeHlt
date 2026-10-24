I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet file is longer than one read. I'll continue from the cut-off and review each packet against the source.The packet is six reviews. I'll check the source behind the suspicious branches and only report what the code actually does.## PACKET C-0089

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/dashboard_api.py:611-625` | `tradenet_models_payload` keeps every dict value. `models/tradenet_registry.json` has `__active__: {"ETHUSDT": "v5_auto_2026_06_eth"}`, so that meta object is returned as a model whose `version` is `"__active__"`, `file_exists` is false, and `trained_at` is empty. `models_payload` skips keys that start with `_`. The same unguarded loop is in `zone_gate_models_payload` and `rr_models_payload`. | Emit only version entries. Skip meta keys (`_…`, `__active__`) the way `models_payload` does. | The current `tradenet_registry.json`. The list contains a row `version="__active__"`. | Med | 95 | `if key.startswith("_") or not isinstance(entry, dict): continue`, and require a `version` or `model_file` before appending. |
| 2 | `src/control_plane/dashboard_api.py:477` | `total_versions` is `len(reg)`, which counts `_schema_v4_note`, `canonical_schema_version_at_stamp`, and `__active__`. | Count version entries only. | Same registry: the count is larger than the number of model rows. | Low | 95 | Count keys whose values are version dicts. |
| 3 | `src/control_plane/dashboard_api.py:115-120` | `_instruments_from_disk` takes the last `_` segment of `results/run_*`. `ReportWriter._folder_stem` appends `__<range>` and `_<config_descriptor>`, so the last segment is the descriptor or the range, and `_is_symbol` drops it. The instrument token is never recovered. | Parse the instrument with the same grammar as `_is_run_dir_name` in this module (`run_<ts>_<INSTR>` plus an optional suffix). | Folder `run_20260916_172925_SOLUSDT__20240522..20260521_v2_htfcrt`. Last segment is not `SOLUSDT`, so disk discovery misses `SOLUSDT` when config and `KNOWN_INSTRUMENTS` also lack it. | Med | 88 | Reuse `_is_run_dir_name` / take the token immediately after `run_<8digits>_<6digits>_`. |
| 4 | `src/control_plane/dashboard_api.py:661-662,711` | `filtered = bool(direction or outcome)` is never read. `total_count_estimate` stays the unfiltered file-size estimate. Record paging itself does honor the filter, and `has_more` is filter-aware. | When a filter is on, estimate or count the filtered matches, and keep `count_is_estimate` honest. | `direction=long` on a file that is half short. The UI (`server.py` around the opportunities page label) prints the full-file total as the page count. Next still stops on `has_more`. | Med | 92 | If `filtered`, set `total_count_estimate` from `matched` once the scan finishes, or drop the unused flag and document that the total is unfiltered. |
| 5 | `src/control_plane/dashboard_api.py:663,687` | `page <= 0` makes `skip` negative. `matched <= skip` is then false, so the handler returns the first page and echoes the non-positive page number. `server.py:1701` clamps `per_page` and does not clamp `page`. | Treat `page < 1` as page 1, or reject it. | `GET /api/opportunities?page=0`. Body `page` is 0 and `records` are the first page. Slice behaviour not executed in this session (UNVERIFIED runtime); the branch is in the source. | Low | 90 | `page = max(1, page)` before `skip`. |

Need to see: none. `_read_json`, `require` / `require_section`, and the active config `v2_htfcrt_2026_08` `symbol_map` were read. `symbol_map` keys are instrument symbols, which matches `set(symbol_map)`.

No High issue.

## PACKET C-0090

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/dashboard_api.py:726-738` | `_find_opportunity_file` and `scan_jobs_payload` join `LOGS_DIR / instrument` with the query string. `server.py:1706` passes `instrument` through. `..` and separators walk out of `logs/`. | Accept only a single symbol token (`A–Z`, `0–9`). | `instrument=..` makes `run_dir` the parent of `logs/` (`is_dir()` is true) and the scan walks that directory. Join result not executed (UNVERIFIED runtime). | Med | 88 | Reject names that are not `^[A-Z0-9]+$` before joining. |
| 2 | `src/control_plane/dashboard_api.py:811-825` | Any exception after some rows are counted (`float(rr_achieved)` or `float(session)`) is swallowed. The function then returns the partial tallies with no `error` key. | Fail the payload, or skip the bad row and finish the 10,000-row window. | A record `{"rr_achieved": "n/a", "direction": "long"}` after 100 good rows. Response `total_sampled` is 100 and `avg_rr` covers only those rows. | Med | 92 | Catch `TypeError`/`ValueError` per field, skip that row, and add `"error"` if the file itself cannot be read. |
| 3 | `src/control_plane/dashboard_api.py:936-937` | Stride aims at ~2,000 lines, then `scatter[:300]` keeps the first 300 accepted points, which sit in the earliest part of the file. | Keep a uniform 300 across the stride, or cap while sampling. | A 20,000-line file. Stride 10. The 300 points are the first ~3,000 lines. Later quarters never appear on the scatter. `outcomes_over_time` still uses the full stride. | Med | 93 | Reservoir-sample 300, or `stride = max(1, total_lines // 300)` for the scatter. |
| 4 | `src/control_plane/dashboard_api.py:903` | `float(feats.get("rsi_14", 50) or 50)` treats RSI `0` or `0.0` as missing and plots 50. | Use 50 only when the key is absent or non-numeric. | `{"features": {"rsi_14": 0.0}, "rr_achieved": 0, "outcome": "TIMEOUT"}` plots `x=50`. | Low | 96 | `rsi = feats.get("rsi_14"); rsi = 50.0 if rsi is None else float(rsi)`. |
| 5 | `src/control_plane/dashboard_api.py:855` | Every scanner file is labeled `Completed`, and `rec` is always `estimate - 1`, including files whose first line is not a `run_header`. | Subtract a header only after the header parse succeeds. Leave status unknown when the file has no completion marker. | A run directory whose `opportunities.jsonl` has no `type=run_header` shows one less than the estimate and `status=Completed`. | Low | 80 | Subtract 1 only inside the `hdr.get("type") == "run_header"` branch. |
| 6 | `src/control_plane/dashboard_api.py:984-985` | `start = (page - 1) * per_page` is used as a Python slice. A negative page is a negative slice, so the page contents are a real middle span of the CSV. `server.py:1726` does not force `page >= 1`. | Reject `page < 1` or clamp it. Return an empty page only past the end. | 200 trades, `page=-1`, `per_page=50` → `rows[-100:-50]`, i.e. trades 100–149, with `page` still `-1`. Slice not executed (UNVERIFIED runtime); the indices follow from the source. | Med | 92 | `if page < 1: page = 1` before slicing. |

Need to see: none. `_resolve_run`, `_VOLATILITY_REGIME_LABEL`, and one real opportunities line (`logs/XAUUSD/xauusd_phase1_20260723/opportunities.jsonl`) were read. That file’s `session` is numeric and its timestamp is `YYYY-MM-DD HH:MM:SS`, so the quarter parse matches that writer. `_safe_float` matches its docstring.

No High issue.

## PACKET C-0091

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/run_linkage.py:133-149` | For every resolved run, the loop keeps the lexicographically last `logs/<instrument>/<subdir>` that contains an artifact name. It does not compare that subdir to `run_id`. If that dir or a parquet layer exists, `method` is `"named"` and the function returns, so the registry row for this `run_id` is never read. The module text says scanner dirs are not named like backtest runs and that the registry is the explicit link. | Attach `logs/` only when the subdir is tied to this run (registry, manifest id, or a name that contains the run id). A scanner dir for the instrument must not hide the registry entry. | `results/run_20260101_000000_XAUUSD/` plus `logs/XAUUSD/zzz_not_this_run/opportunities.jsonl` plus a registry row whose `logs_dir` is a different folder. The payload’s `logs.dir` is `zzz_not_this_run` and `method` is `"named"`. | High | 94 | Delete the “last subdir wins” assignment. Set `method` to `"manifest"` only for a parquet-name hit, and fall through to the registry when the logs dir is not run-specific. |
| 2 | `src/utils/run_linkage.py:143-148` | The parquet-name join is commented as the manifest step, then `method` is set to `"named"`. The docstring’s `"manifest"` value is never assigned. | Use `"manifest"` when the only hit is `_parquet_layers`, and `"named"` when the link is actually name-matched to this run. | A run with no scanner subdir and one logs directory whose name contains the run folder name. Returned `method` is `"named"`. | Med | 96 | `result["method"] = "named" if result["logs"]["dir"] else "manifest"`. |
| 3 | `src/control_plane/dashboard_api.py:1110-1113` | `losses = n - wins`, so `pnl == 0` counts as a loss. `avg_rr_loss = gross_loss / losses` divides the sum of strictly negative PnL by a larger count. | Divide absolute loss by the number of trades with `pnl < 0`. | PnL `[1.0, -1.0, 0.0]`. `avg_rr_loss` is `0.5`. The losing trade’s magnitude is `1.0`. Win rate is `33.33` because the flat trade is in `n`. | Med | 94 | `loss_n = sum(1 for p in pnl if p < 0)` and `avg_l = gross_l / loss_n if loss_n else 0.0`. |
| 4 | `src/control_plane/dashboard_api.py:1129-1132` | `executive_payload` accumulates in CSV row order. `equity_curve_payload` sorts by `opened_at` first (`:1025`). The same date key then keeps the last write, so an out-of-order file attributes cumulative PnL to the wrong day. | Sort by `opened_at` before the cumulative sum, same as the equity curve. | Rows `opened_at` `2026-08-02` (+1R) then `2026-08-01` (+1R). The `2026-08-01` point stores cumulative `2.0`. | Med | 82 | Sort `trades` by `opened_at` before the loop. |
| 5 | `src/control_plane/dashboard_api.py:1103-1104,1185` | A trades-file read error clears `trades` and the payload still returns `ok: true` with zeroed KPIs. | Return `ok: false` and the exception text. | `XAUUSD_trades.csv` unreadable (permissions or undecodable bytes). Client sees a successful run with `n_trades: 0`. | Med | 90 | On exception return `{"ok": False, "error": str(exc), ...}` and skip the KPI block. |
| 6 | `src/control_plane/dashboard_api.py:1163-1165` | `int(ym[5:7])` is outside a try. One bad `monthly_pnl` key raises, and `do_GET` turns that into HTTP 400 for the whole executive payload. The backtest writer emits `%Y-%m` (`backtest_v2.py` monthly rollup). This is the foreign-key edge. | Skip keys whose month is not 1–12. | Summary `monthly_pnl: {"2026-xx": 1.0}`. `int("xx")` raises `ValueError`. | Low | 86 | Wrap the parse and `continue` on `ValueError`. |
| 7 | `src/control_plane/dashboard_api.py:1157-1171` | `opportunity_density[].cells` is `monthly_pnl` rounded to 1 decimal. Months with no key are `0.0`. | Return monthly PnL under a PnL name, and leave missing months empty. | A year whose summary has only `"2026-01": 1.25` yields `cells[0] == 1.2` and `cells[1] == 0.0`. | Med | 74 | Rename the field to `monthly_pnl` and use `None` for missing months. |

Need to see: none. `_resolve_run`, `_session_bucket_ui`, `_SESSION_ORDINAL_TO_NAME` (`4 → CLOSED`, which correctly stays out of the four UI buckets), and `_parquet_layers` were read.

High test (not executed; UNVERIFIED that pytest collects it):

```python
def test_resolve_artifacts_registry_not_hidden_by_scanner_dir(tmp_path, monkeypatch):
    import json
    from utils import run_linkage
    results = tmp_path / "results"
    run = results / "run_20260101_000000_XAUUSD"
    run.mkdir(parents=True)
    (run / "XAUUSD_trades.csv").write_text("trade_id,opened_at\n", encoding="utf-8")
    scanner = tmp_path / "logs" / "XAUUSD" / "zzz_not_this_run"
    scanner.mkdir(parents=True)
    (scanner / "opportunities.jsonl").write_text("{}\n", encoding="utf-8")
    linked = tmp_path / "linked_logs"
    linked.mkdir()
    reg = tmp_path / "registry.json"
    reg.write_text(json.dumps({"XAUUSD": {"run_20260101_000000_XAUUSD": {"logs_dir": str(linked)}}}))
    monkeypatch.setattr(run_linkage, "RESULTS_DIR", results)
    monkeypatch.setattr(run_linkage, "LOGS_DIR", tmp_path / "logs")
    monkeypatch.setattr(run_linkage, "REGISTRY_PATH", reg)
    out = run_linkage.resolve_artifacts("XAUUSD", "run_20260101_000000_XAUUSD")
    assert out["method"] == "registry"
    assert out["logs"]["dir"] == str(linked)
```

Fails today: `method` is `"named"` and `logs.dir` is `zzz_not_this_run`.

## PACKET C-0092

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/retrieval_api.py:56` and `src/retrieval/retriever.py:116` | `search_payload` forwards `int(top_k)`. `Retriever.retrieve` and `LexicalIndex.search` use `k = top_k or default`, then `hits[:k]`. `0` becomes the default. A negative `k` is truthy, and the slice keeps every hit except the tail. The broad `except` does not run, so the body is `ok: true`. | Reject `top_k < 1`, or treat it as an empty hit list. | `top_k=-1` returns `hits[:-1]` of the candidate pool. `top_k=0` returns `top_k_default` hits. Slice not executed (UNVERIFIED runtime); both `or` and `[:k]` are in the source. | Med | 92 | In `search_payload`, if `int(top_k) < 1` return `{"ok": false, "error": "top_k must be >= 1"}`. In `retrieve`, use `if top_k is None`. |
| 2 | `src/control_plane/server.py:169-176` | `/files?glob=` is `REPO_ROOT.glob` with only `is_file()` and `relative_to`. An exact pattern `.env` lists the secrets file. There is no suffix allow-list and no match cap. A pattern that escapes the root makes `relative_to` raise; `do_GET` answers HTTP 400. Escape behaviour was not executed (UNVERIFIED). | Glob only under an allow-listed tree, refuse dotfiles and `..`, and cap the list. | `GET /files?glob=.env` includes `.env` in `files` when that file exists. The file was not opened. | Med | 86 | Resolve each match, require `is_relative_to(REPO_ROOT)`, skip names starting with `.`, and cap the list. |

Need to see: none. `retrieve`, `LexicalIndex.search` (`return hits[:k]`), `command_spec_to_json` (always sets `category`), and `Retriever._suffix` were read. The packet’s `_suffix` block omits the decorator; the source has `@staticmethod` immediately above the def, so `self._suffix(...)` is valid.

`format_for_claude`, `commands_payload`, and `backtest_history_payload` have no further defect in the pasted logic. `content_sha` is a `str` default `""`.

No High issue.

## PACKET C-0093

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/dot_graph_context.py:115-123` | After a non-zero overlap or entrypoint hit, every keyword substring adds `0.5` (`flow_keyword_weight` on the active config). A flow with fewer real members can outscore the flow with the larger overlap. The docstring calls this a tiebreaker. | Add the keyword term only when the module-overlap plus entrypoint scores are equal. | Flow A overlap 2, keyword hits 0, score 2. Flow B overlap 1 and keywords `event`, `registry`, `command`, `audit` all substrings of executed names, score `1 + 2 = 3`. B wins. | Med | 86 | Compute `base = overlap + entrypoint`. Let keywords break ties: `if base > best_base or (base == best_base and kw > best_kw)`. |
| 2 | `src/control_plane/dot_graph_context.py:154-162` | If the winning flow matched only because `entrypoint` is in the executed set, `executed ∩ members` is empty and `touched` becomes every member. The entrypoint is omitted. | Put the entrypoint in `touched_modules`, and list members as the flow catalogue separately. | Executed `["runtime.backtest_v2"]`, members do not include it, entrypoint does. `touched_modules` is the full member list. | Med | 78 | `touched = [m for m in executed if m in members or m == flow.get("entrypoint")] or members`. |
| 3 | `src/control_plane/dot_graph_context.py:176-188` | The fallback keeps every edge that touches the capped module set (`_MAX_GRAPH_NODES` is 6). `_neighbors` then cuts each direction to `_MAX_NEIGHBORS` (12). `edges` / `edge_count` stay uncapped, so they disagree with `nodes[].depends_on`. The module contract calls this neighbourhood bounded. | Cap the edge list to the same neighbour limit that `nodes` shows. | One executed module with 40 import edges. `edge_count` is 40 and `depends_on` has 12 names. | Med | 88 | After building `nbr_edges`, drop edges whose endpoint is past the 12-name cap, and set `edge_count` from that set. |

Need to see: none. `_file_to_module`, `_load_manifests`, `_parse_edges`, and the seven `flow_context/*.json` keyword lists were read. `build_flow_code_context` line slicing uses an inclusive `end_lineno` as an exclusive slice end, which is the right window.

No High issue.

## PACKET C-0100

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/jobs.py:269-270` | `stop_run` returns the record unchanged when `_processes` has no `Popen`. `_execute_run` sets `status` to `"running"` and only then constructs `Popen` and registers it (`:316-341`). A stop in that window does not set a cancel flag, so the subprocess still starts. After a registered process is signalled, the worker does keep `status == "stopped"` (`:361`). | Under the lock, mark the run stopped before returning. `_execute_run` must re-check that flag immediately before `Popen` and must not start the process. | Queued record, `_processes` empty. `stop_run` returns `status="queued"`. The worker later reaches `Popen`. Not executed (UNVERIFIED runtime); both branches are in the source. | High | 93 | If `proc is None`, set `status="stopped"` and `ended_at` under the lock and persist. In `_execute_run`, hold the lock across the stop check and the `_processes` insert. |
| 2 | `src/control_plane/jobs.py:229-239` | `create_run` uses `_extract_instrument` as a single path segment under `logs/` and `results/`. The explicit branch returns `str(args["instrument"]).strip().upper()` with no separator check (`jobs.py:50-52`). `..` resolves outside those roots. `mkdir` runs before the worker thread. | Keep the directory under `_logs_root` and `_results_dir`. Reject `..`, slashes, and drive prefixes. | `user_args={"instrument": ".."}` → `logs / ".."`, which resolves to the repo root. Path join not executed (UNVERIFIED runtime). | High | 92 | After `_extract_instrument`, require `^[A-Z0-9]+$`. Else use `GENERAL`. |
| 3 | `src/control_plane/report_api.py:171-172,199-219` | The docstring says the LLM text is exactly the workbook. `excel_bytes` writes every stdout and stderr line. `_build_excel_context` keeps the last `_STDOUT_CHARS` (6000) and `_STDERR_CHARS` (2000). The same docstring says ~3000 stderr characters. | Either feed the LLM the same bytes the workbook contains, or state that the prompt is a tail. Use one stderr budget. | Stdout of 10,000 characters. The xlsx has the first lines. The prompt has the last 6,000. `_STDERR_CHARS` is 2000 in the module. | Med | 95 | Change the docstring to “tail of stdout/stderr”, set the comment to 2000, or truncate the workbook the same way. |
| 4 | `src/control_plane/report_api.py:236` | `str(art.get("size") or "")` renders a 0-byte artifact as a blank size. `excel_bytes` writes `art.get("size", "")`, so 0 stays 0. | Show `0` when size is 0. | `{"path": "a.txt", "exists": true, "size": 0}` → context size column is empty. | Low | 96 | `"" if art.get("size") is None else str(art.get("size"))`. |
| 5 | `src/control_plane/report_api.py:49-51` | `export KEY=VALUE` stores the key `export KEY`. `KEY="value" # note` strips one leading quote and keeps the rest, because `strip('"')` is not a matched-pair parse. `.env` was not read. | Honor a leading `export` and take a quoted value only up to the closing quote. | Line `export GROQ_API_KEY="abc" # x`. Environ key is `export GROQ_API_KEY` and the value includes the trailing quote and comment. | Low | 90 | Strip one optional `export `. For a leading quote, cut at the next unescaped quote. |

Need to see: none. `_execute_run`, `_extract_instrument`, `_env_required`, `excel_bytes`, `stop_payload`, and `RunRecord` were read. `snapshot` / `RunRecord` from the unresolved list are the dataclass in `cp_types.py`; they do not change the stop or path findings.

High tests (not executed; UNVERIFIED collection):

```python
def test_stop_queued_run_marks_stopped_before_popen():
    import threading
    from control_plane.cp_types import RunRecord
    from control_plane.jobs import JobManager
    mgr = JobManager.__new__(JobManager)
    mgr._lock = threading.Lock()
    mgr._processes = {}
    rec = RunRecord(run_id="abc", command_id="c", args={}, command_line=["python", "-c", "pass"], status="queued", started_at="t")
    mgr._records = {"abc": rec}
    out = mgr.stop_run("abc")
    assert out.status == "stopped"
    assert out.ended_at
```

Fails today: `proc is None`, so `status` stays `"queued"`.

```python
def test_create_run_instrument_stays_under_logs(tmp_path, monkeypatch):
    import threading
    from control_plane.jobs import JobManager
    from control_plane.cp_types import CommandSpec
    monkeypatch.setattr(threading.Thread, "start", lambda self: None)
    spec = CommandSpec(id="t.echo", title="t", description="t", category="t", mode="shell", script="python", args_schema=())
    mgr = JobManager(specs=(spec,), repo_root=tmp_path, state_dir=tmp_path / "state")
    rec = mgr.create_run("t.echo", {"instrument": ".."})
    stdout = __import__("pathlib").Path(rec.log_paths["stdout"]).resolve()
    assert stdout.is_relative_to(mgr._logs_root.resolve())
```

Fails today: `logs / ".."` resolves to `tmp_path`, outside `tmp_path / "logs"`. `Thread.start` is patched so no subprocess runs. `mkdir` of `logs/..` is `tmp_path` itself.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
