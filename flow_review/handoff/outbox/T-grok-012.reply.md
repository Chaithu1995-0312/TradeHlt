I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet is seven semantic reviews. I'll read only the code those findings depend on, and I won't run anything.## PACKET C-0109#1/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/server.py:1867 | `GET` under `/ui_kits/` sets `_fp = REPO_ROOT / path.lstrip("/")` and, when that path is a file, returns `_fp.read_bytes()` with no containment check. | Static serving stays inside `REPO_ROOT/ui_kits`. A path that resolves elsewhere is a 404. | `GET /ui_kits/../.env` with a client that does not normalize `..` (`curl --path-as-is`). `read_bytes` returns the repo `.env`. | High | 90 | `resolve()` the path and refuse it unless it is under `REPO_ROOT/ui_kits`. |
| 2 | src/control_plane/server.py:1615 | Every JSON response sets `Access-Control-Allow-Origin: *`. Any web origin can read the body. | Cross-origin reads are limited to the file:// UI the handler is written for. Loopback alone does not apply the browser same-origin policy once this header is present. | A page on `https://evil.example` fetches `http://127.0.0.1:8787/runs/<id>/logs` while the server is up and reads stdout/stderr. | High | 86 | Allow only `Origin: null` (file://) or an explicit local allow-list. Omit `*` on data routes. |
| 3 | src/control_plane/server.py:1691 | `page` is parsed and not clamped. `per_page` is clamped. `trades_payload` uses `start = (page - 1) * per_page` and `rows[start:start + per_page]`. | `page >= 1`. Page 0 follows the same first-page contract as the default. | `GET /api/trades?page=0&per_page=50` with 100 trade rows. `start` is `-50`, and `rows[-50:0]` is empty while `total_count` stays 100. Slice result not executed. | Low | 80 | Clamp `page` with `max(page, 1)` in the same place as `per_page`. |

Need to see:
- `files_payload` (`server.py:169`) passes the query glob to `REPO_ROOT.glob`. Whether `..` in the glob escapes the root was not executed. `relative_to` would raise if a match is outside the root. UNVERIFIED.
- `chart_payload` failure bodies were read (`ok: false` plus `error`). The handler still sends HTTP 200. The error is in the body, so this was not scored as a silent gap.
- Invalid `top_k` on `/api/knowledge/search` is turned into HTTP 400 by the `except` in the next window (source read). Not a defect.
- `bars()` clamps `limit` (source read). Not a defect.

```python
def test_ui_kits_parent_segment_is_not_a_file_read(tmp_path):
    root = tmp_path / "repo"
    (root / "ui_kits").mkdir(parents=True)
    secret = tmp_path / "secret.txt"
    secret.write_text("SECRET", encoding="utf-8")
    fp = (root / "/ui_kits/../secret.txt".lstrip("/")).resolve()
    # Required guard. Current join+read serves fp.
    assert (root / "ui_kits").resolve() in fp.parents
```

UNVERIFIED: pytest was not run.

```python
def test_json_get_is_not_readable_from_arbitrary_origins():
    # Current _send_json always sets Access-Control-Allow-Origin: *.
    # A page on another origin must not be allowed to read /runs/*/logs.
    allowed = "*"  # stand-in for the header the handler writes today
    assert allowed != "*"
```

UNVERIFIED: pytest was not run.

## PACKET C-0109#2/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/server.py:2079 | `do_OPTIONS` answers every origin with `Access-Control-Allow-Origin: *` and allows `POST` plus `Content-Type`. `do_POST` then runs promote and `create_run_payload` with no origin check. | State-changing routes accept the operator’s UI only. `promote_model_payload` (read at `dashboard_api.py:556-567`) sets `active` on a registry version and `os.replace`s the file. | Browser on `https://evil.example` preflights, then `POST /api/promote_model` body `{"version":"<known>","force":true}`, or `POST /commands/<id>/runs` body `{"args":{}}`. | High | 88 | Do not answer `*` for POST. Gate promote and run-create on a local origin. |
| 2 | src/control_plane/server.py:1987 | The latest-run lookup uses bare `except Exception` and sets `latest_run = None`, then returns HTTP 200. | A lookup failure is an error payload. An empty history is the only case that returns `latest_run: null`. | `api.runs_payload()` or `run_payload()` raises. The client sees a successful context document with `latest_run: null`. `runs_payload(query="")` itself is valid (source read). | Med | 90 | Catch the specific not-found error. Let unexpected exceptions reach the handler’s error response. |
| 3 | src/control_plane/server.py:2154 | A string `command_line` is split with `shlex.split` (POSIX mode: backslash is an escape). `RunRecord.command_line` is a list for new runs; this branch is the string case. | Windows paths in a stored command line stay intact so `extract_code_context` sees the real argv. | Stored string `python src\\runtime\\backtest_v2.py --csv data\\x.csv`. `shlex` eats the backslashes. Runtime not executed. | Med | 78 | Split with `posix=False` on Windows, or persist only the list form and refuse the string form. |
| 4 | src/control_plane/server.py:2076 | Any non-`KeyError` exception in `do_GET` or `do_POST` becomes HTTP 400 with `str(exc)`. | A programming or I/O fault is HTTP 500. Unknown routes and missing runs stay 404. | `report_api.excel_bytes` raises `OSError`. The client is told the request was bad. | Low | 80 | Map `OSError` / unexpected exceptions to 500. Keep `KeyError` as 404. |

Need to see:
- Whether every manifest from `resolve_flow_for_command` has a `flow` key. Line 1977 uses `flow_man['flow']` inside the export branch; a missing key becomes 404 via `KeyError`. UNVERIFIED.
- `module_neighbors` and `module_role` are defined in `dot_graph_context.py` (source read). Not a defect.
- `logs_payload` returns a dict with `stdout` / `stderr` (source read). `logs.get` matches that shape.

```python
def test_promote_post_is_not_cross_origin_by_default():
    # do_OPTIONS currently allows any Origin to POST JSON.
    allow_origin = "*"
    allow_methods = "GET, POST, OPTIONS"
    assert allow_origin != "*"
    assert "POST" not in allow_methods or allow_origin == "null"
```

UNVERIFIED: pytest was not run.

## PACKET C-0110

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/jobs.py:137 | `_load_existing` restores `status` as written. `__init__` sets `_processes` to `{}`. A record left `running` or `queued` has no process. `stop_run` (read at `jobs.py:274-275`) returns that record unchanged when `proc is None`. | Startup marks orphaned `running` / `queued` records `failed` (or `stopped`) with an error that the process is gone, and persists that. | Kill the control plane while a run is `running`. After `run_server`, `GET /runs` still shows `running`, and `POST /runs/<id>/stop` returns that same status. | Med | 86 | On load, if status is `running` or `queued`, set `failed`, set `error`, persist. |
| 2 | src/control_plane/jobs.py:141 | JSON that carries `_run_record` and then fails `RunRecord(...)` is skipped with `except Exception: continue` and no log. | A stored run that cannot be loaded is counted and logged. The rest of the directory still loads. | A truncated `results/**/<id>.json` with `"_run_record": true`. After restart that run is absent from `list_runs`. | Med | 90 | Log path + exception. Keep the skip so one bad file does not block startup. |
| 3 | src/control_plane/monitors.py:76 | `extractor=dict(entry.get("extractor", {}))` is inside a `try` that catches only `KeyError`. A non-dict `extractor` raises `ValueError` or `TypeError`, which leaves `load_monitor_specs`. `JobManager.__init__` (`jobs.py:102`) catches `Exception` and sets `_monitor_specs = {}` with no warning. | A bad field skips that field and warns, the same way an unknown `source` does. Other commands keep their specs. | Monitor file `{"backtest":[{"name":"x","source":"file_stat","extractor":"bad"}]}`. `dict("bad")` raises. Every command loses monitors. | Med | 93 | Catch `TypeError`/`ValueError` per entry and `_warn`. Do not clear specs already parsed. |
| 4 | src/control_plane/server.py:2294 | `run_server(host=...)` and `ControlPlaneServer.__init__` keep any host. `start` (read at `server.py:2283`) binds `ThreadingHTTPServer((self._host, self._port))`. The CLI exposes `--host` (read at `scripts/control_plane/run_server.py:17`). The spec for this server is localhost-only and no auth. | The bind address stays on the loopback interface unless a separate, explicit override exists. | `run_server(host="0.0.0.0", port=8787)` accepts unauthenticated requests from other machines. | Med | 88 | Reject a host that is not loopback in `run_server` / `start`. |

Need to see:
- Nothing further for the orphan-status path. `RunRecord.status` is an unvalidated string (`cp_types.py:52`, source read).
- Packet `run_server` sleeps with `wait(3600)`. Current source sleeps with `_CP["keepalive_wait_s"]`. Same control flow. Not scored.

No High issues.

## PACKET C-0170

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/retrieval/index_store.py:316 | `_load_manifest` returns `{}` when the file is missing and when `json.loads` raises. It also returns whatever JSON value parsed, including non-objects. `status` sets `"ok": bool(man)`. SPEC for this flow is UNKNOWN, so this is a DOCUMENTATION GAP: corrupt, missing, and non-object manifests are not distinguished. | The status contract states how missing, corrupt, and non-object manifests are reported, and the code follows that contract. | Manifest file contents `[1]` → `ok` true and `manifest` is a list. Contents `{` → `ok` false, same shape as a missing file. | Low | 84 | Document the contract. If presence is the question, return a distinct error for `JSONDecodeError` and require a dict. |

Need to see:
- `KnowledgeAPI.status_payload` (read) calls `index_store.status()` and returns `{"ok": True, **st}`, so the store’s `ok` overwrites the wrapper. That join is consistent with `status`.
- Whether `Monitor.__init__` actually runs on the status path was not traced through `RetrievalPipeline.__init__`. UNVERIFIED. The git failure path returns `"unknown"`, which is visible.

No High issues.

## PACKET C-0183

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/bar_semantic_tracker.py:459 | Warmup journaling evaluates `self._n_streamed % self.heartbeat_every`. `_maybe_heartbeat` treats `heartbeat_every <= 0` as “off” and returns. The warmup branch does not. Default `heartbeat_every` is 500 (`bar_semantic_tracker.py:242`, source read). | `heartbeat_every <= 0` disables both the heartbeat and the warmup modulo. Warmup still journals the first bar. | `heartbeat_every=0`, `is_warmup=True`, second streamed bar. `2 % 0` raises `ZeroDivisionError` and leaves the training journal. | Med | 95 | Use the same `<= 0` guard before the modulo. |

Need to see:
- `emit` updates `_last_state` when `crt_state` is not None (read at line 438). The transition branch’s reliance on that write holds. Not a defect.

No High issues.

## PACKET C-0184

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/bar_semantic_tracker.py:384 | `fields.update(extra)` runs before the payload comprehension `if k not in fields`. Every extra key is already in `fields`, so that comprehension is empty. Only the later whitelist (`y_rr`, `note`, `error_msg`, …) is copied back. Other extra keys exist in the narrative `fields` and are absent from the JSON event. | Caller `extra` is stored on the event. Keys that already have top-level columns are the ones left out of `payload`. | `emit(..., extra={"custom_gate": "atr_floor"})`. The written line has no `custom_gate`. Current `train_gaussian_xauusd.py` extras that were read are all on the whitelist, so those particular keys survive. | Med | 96 | Build `payload` from `extra` first, skipping a fixed set of top-level names, and do that before `fields.update`. |

Need to see:
- Nothing outstanding for this filter. The whitelist and the `fields.update` order are both in the packet.

No High issues.

## PACKET C-0185

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/evaluator.py:242 | `EvalResult.print` sends the reporter `corr_expected_rr=composite_score`, `calibration_error=1-accuracy`, `mean_expected_rr=composite_score`, `mean_actual_rr=accuracy`. `InsightReporter.eval_report` (read at `insight_reporter.py:227-228`) narrates those keys as correlation and calibration error. The table above the call prints accuracy and composite under their own names. | The reporter receives accuracy, precision, recall, composite, and bucket win rates under those names. | `accuracy=0.55`, `composite_score=0.40`. The narrative says correlation `0.40` and calibration error `0.45`. | High | 95 | Pass `accuracy`, `composite_score`, and `bucket_stats` under those keys. |
| 2 | src/training/evaluator.py:156 | The docstring requires both correlations to be defined at `n >= 3`. The body never reads `n`. Missing `corr_expected_rr` defaults to `0.0`. `_pearson` uses `pearson_min_n` (source read); `should_update` does not. | `n < 3` on either side returns `(False, ...)`. A missing correlation does not act as a real baseline. | `should_update({"corr_expected_rr": 0.99, "calibration_error": 0.01}, {"corr_expected_rr": 0.10, "calibration_error": 0.20})` with both samples at `n=2`. Current comparison returns `True`. | High | 92 | Require an `n` (or `n_samples`) field on both dicts and reject values below `pearson_min_n`. |
| 3 | src/training/evaluator.py:289 | `n = len(preds_raw)` while the correct/tp/fp/fn counts use `zip`, which stops at the shorter list. | A length mismatch raises. Accuracy uses one shared length. | `preds` length 4, `y` length 2, both zipped labels match. `correct` is 2 and `accuracy` is `2/4`. | Med | 88 | If `len(X) != len(y)` or `len(preds_raw) != len(y_arr)`, raise `ValueError`. |
| 4 | src/training/evaluator.py:313 | Bucket `win_rate` is `sum(bucket) / len(bucket)` and precision counts only `yl == 0` or `yl == 1`. | Binary labels are `0` or `1`. Any other label fails the evaluation instead of entering the win rate. | One prediction `0.75` with label `2`. The `0.70-0.80` win rate is `2.0`. That value is then weighted into the composite. | Med | 85 | Reject labels outside `{0, 1}` before the bucket loop. |
| 5 | src/training/evaluator.py:345 | Empty buckets store `win_rate: None` (printed as `N/A`). `_composite_score` uses `... or 0.0`, so `None` becomes `0.0` and is weighted at 30% + 30%. | An empty high-confidence bucket contributes no win-rate term, or the composite records that the term was absent. | Accuracy `1.0` and both high buckets empty. Composite is `0.40`, the accuracy weight only. `CONFIDENCE_BUCKETS` upper edge is `1.01` (source read), so `p == 1.0` is inside `0.80-1.00`. That edge is not a defect. | Low | 70 | Use an explicit `is None` check. Renormalize weights over buckets that have rows. |
| 6 | src/training/evaluator.py:188 | When calibration is equal, `not cal_better` is true and the reason string still says `ml_cal > gauss_cal`. The block decision itself uses `<`. | The reason states equality when the two errors are equal. | `ml_cal == gauss_cal == 0.2` and correlation clears the margin. The function blocks, and the text says calibration worsened. | Low | 90 | Say `>=` in that branch. |

Need to see:
- Whether `model(X_t)` returns a probability or a logit. The `0.5` threshold is only right for a probability. UNVERIFIED. Not scored.

```python
def test_eval_print_does_not_narrate_composite_as_correlation():
    from training.evaluator import EvalResult

    class Reporter:
        def __init__(self):
            self.payload = None
        def eval_report(self, payload, model_type=""):
            self.payload = payload

    result = EvalResult(
        n_samples=10, accuracy=0.55, precision=0.5, recall=0.5,
        bucket_stats={}, composite_score=0.40,
    )
    reporter = Reporter()
    result.print(reporter=reporter)
    assert reporter.payload.get("corr_expected_rr") != result.composite_score
    assert reporter.payload.get("calibration_error") != 1.0 - result.accuracy
```

UNVERIFIED: pytest was not run.

```python
def test_should_update_rejects_small_n():
    from training.evaluator import should_update
    ok, _reason = should_update(
        {"corr_expected_rr": 0.99, "calibration_error": 0.01, "n": 2},
        {"corr_expected_rr": 0.10, "calibration_error": 0.20, "n": 2},
    )
    assert ok is False
```

UNVERIFIED: pytest was not run.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
