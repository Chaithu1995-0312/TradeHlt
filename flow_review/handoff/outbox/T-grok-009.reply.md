I'll read the handoff file first and follow it exactly with read-only search, no edits or commands.The handoff points at `C_batch06.md`. I’ll open that packet file next and review every packet in order.The packet file is long; I’ll keep reading from the cutoff so every packet’s code and KNOWN list is in view.I’ll sample a prior reply for the table format, then read the source around each packet’s “Need to see” items.I’ll verify the likely mismatches in the registry, dashboard, and chart code against the real argparse and call sites.Review is from source reads only. No commands or pytest were run; every example and test below is **unverified** by execution.

## PACKET C-0097#1/3

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/registry.py:414-416` | `backtest.v2` ArgSpec defaults `--sweep-age=20`, `--decay=0.10`, `--threshold=0.75`. `merge_command_args` + `build_command_line` always emit those flags. `backtest_v2.main` treats any non-`None` CLI value as a JSON override (`max_sweep_age_candles` / `score_decay_lambda` / `score_threshold`). | Leave those flags unset unless the operator sets them, so the production JSON CRT knobs run. Spec: orchestrate the existing CLI without changing engine internals. | Control-plane run of `backtest.v2` with only `--csv`. JSON `score_threshold` 0.62 is replaced by 0.75. | High | 93 | Set those three ArgSpec `default=None` (same pattern as `--htf` / `--capital`). |
| 2 | `src/control_plane/registry.py:16-19` used at `:221`, `:258`, `:281`, `:404`, `:478` | `_KNOWN_INSTRUMENTS` is eight FX names. Choice fields for prepare/tuner/scanner/backtest cannot name `XAUUSD` / `BTCUSDT` / `ETHUSDT`. `merge_command_args` rejects them. | Include the instruments the rest of the system actually runs (dashboard `KNOWN_INSTRUMENTS` already has XAUUSD/BTCUSDT/ETHUSDT; standing probe is XAUUSD). | UI backtest of `data/mt5/XAUUSD_M15.csv` with instrument `XAUUSD` → `Invalid value for instrument`. | High | 95 | Extend `_KNOWN_INSTRUMENTS` (or share dashboard’s list) and keep `AUTO` on backtest. |
| 3 | `src/control_plane/registry.py:336` | `--data-dir` `applies_to=("promote",)` only. For `subcommand=from-report`, merge forces `data_dir=None` and the flag is omitted. The CLI `from-report` parser has `--data-dir` **required**. | Pass `--data-dir` for `from-report` (script requires it for re-validation). | UI `promotion.manager` / from-report with a ValidationReport JSON. argparse fails missing `--data-dir`. | High | 94 | `applies_to=("promote", "from-report")`, keep default `"data"`. |
| 4 | `src/control_plane/registry.py:410` | Help says `--risk-pct` is “% of capital (0.01–5.0)”. `backtest.risk_pct_per_trade` is a **fraction** (`docs/governance/config_unit_registry.json`; active JSON value `0.03`). CLI assigns `cfg.risk_pct_per_trade = args.risk_pct` unchanged. | Same unit as `BacktestConfig.risk_pct_per_trade` (fraction). Label and min/max must match. | Operator types `1` meaning 1%. Sizing uses 1.0 = 100% of capital (config is 0.03). | High | 92 | Help + `min_val`/`max_val` in fraction (e.g. 0.001–0.05), or divide by 100 at the CLI boundary only. |
| 5 | `src/control_plane/registry.py:453-458` | `live.inout_runner` is `mode="module"`, `script="inout.runner"`. `src/inout/` has fetchers + `live_rail/` and **no** `runner.py` (legacy copy under `archive/inout_legacy/`). | Point at a module that exists, or drop the command. | Start Live Runner from the control plane → `python -m inout.runner` → `ModuleNotFoundError`. | High | 96 | Register the live-rail entry (`scripts/live/run_live_rail.py` / `inout.live_rail`) or remove the spec. |
| 6 | `src/control_plane/registry.py:328-331` | `--checkpoint` is optional (`default=None`). CLI `promote` has `--checkpoint` required. | Mark required (or fail in merge when subcommand is `promote`). | `promote` with version + data_dir only. Command line has no `--checkpoint`; argparse fails. | Med | 90 | `required=True` on checkpoint for `promote`. |
| 7 | `src/control_plane/registry.py:307-317` | Default `--output` is `results/validation_report.json`. `artifacts` only list `results/validation/**`. | Artifact glob must match the file the command writes, or default output must live under that glob. | Validator run. Job “artifacts” stay empty while the report sits at `results/validation_report.json`. | Med | 86 | Default `results/validation/validation_report.json`, or add that path to `artifacts`. |
| 8 | `src/control_plane/registry.py:508-522` | `training.discover_zones` has no `--no-promote`. Script default is `promote=True` (`--no-promote` store_false). Description talks about `--promote`, which is default. | Expose `--no-promote` so the UI can register without promoting. | Control-plane Discover Zones always auto-promotes into `zone_gate_registry.json`. | Med | 88 | Add `ArgSpec("no_promote", flag="--no-promote", kind="bool", default=False)`. |
| 9 | `src/control_plane/registry.py:432` | `backtest.bitnet` `--data` default `None` (flag omitted). Script default is `"data.csv"`. | Require a CSV, or default a real `data/*.csv`. | BitNet backtest with empty data field. Process opens `data.csv` at cwd and dies. | Med | 87 | `required=True` + `file_glob="data/*.csv"`. |

Need to see:
- Resolved by read: `_KNOWN_INSTRUMENTS` (`registry.py:16-19`); `ArgSpec`/`CommandSpec` (`cp_types.py`); `merge_command_args` / `build_command_line` (`registry.py:1191-1259`); `backtest_v2.main` override block (`:5098-5108`); `promotion_manager.py` CLI (`:632-653`); `src/inout/` listing (no `runner.py`).
- `?.sha256` is not called in this window.
- Packet enrichment helpers (`_WORKFLOW_STAGE_BY_COMMAND` etc.) are applied in C-0097#3.

High tests (not executed — **unverified**):

```python
def test_backtest_v2_control_plane_does_not_inject_crt_overrides():
    from control_plane.registry import command_map, merge_command_args, build_command_line
    spec = command_map()["backtest.v2"]
    merged = merge_command_args(spec, {"csv": "data/mt5/XAUUSD_M15.csv"})
    cmd = build_command_line(spec, merged)
    assert "--sweep-age" not in cmd and "--decay" not in cmd and "--threshold" not in cmd

def test_backtest_v2_accepts_xauusd():
    from control_plane.registry import command_map, merge_command_args
    spec = command_map()["backtest.v2"]
    merged = merge_command_args(spec, {"csv": "data/mt5/XAUUSD_M15.csv", "instrument": "XAUUSD"})
    assert merged["instrument"] == "XAUUSD"

def test_from_report_includes_data_dir():
    from control_plane.registry import command_map, merge_command_args, build_command_line
    spec = command_map()["promotion.manager"]
    merged = merge_command_args(spec, {"subcommand": "from-report", "report": "results/r.json"})
    cmd = build_command_line(spec, merged)
    assert "--data-dir" in cmd

def test_inout_runner_module_exists():
    import importlib
    importlib.import_module("inout.runner")
```

## PACKET C-0097#2/3

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/registry.py:775` | `analysis.sl_tp_comparator` `instrument` default `"UNKNOWN"` with `choices=_KNOWN_INSTRUMENTS`. `"UNKNOWN"` is not in that tuple. `merge_command_args` raises `Invalid value for instrument`. `generate_cli_matrix_markdown` already special-cases this class (`:1328-1331`). | Default must be in `choices`, or drop `choices` (the script default is `"UNKNOWN"` with no choices). | Launch SL/TP Comparator with only `--csv`. Merge raises before the process starts. | High | 96 | `default=None` and no choices, or default `"EURUSD"` inside `_KNOWN_INSTRUMENTS`. |
| 2 | `src/control_plane/registry.py:604-613` | `training.auto_train` schema has no `--trace-id` / `--analysis-id`. Script both `required=True` (fail-closed). | Declare both as required ArgSpecs so the UI collects them and the command line is legal. | Nightly Auto-Train from the dashboard with data_dir/instruments only. argparse: missing `--trace-id`. | High | 95 | Add required `trace_id` / `analysis_id` ArgSpecs. |
| 3 | `src/control_plane/registry.py:586-587` | Gaussian `--logs` default `[]`. `build_command_line` skips empty lists. Script `gaussian --logs` is `required=True`. | Require logs for the gaussian subcommand (or fail in merge). | `training.train_pipeline` subcommand `gaussian` with auto version, no files. argparse missing `--logs`. | High | 91 | `required=True` on `logs` (applies_to gaussian). |
| 4 | `src/control_plane/registry.py:1105` | (overlap into next window for query_scripts — not in this slice.) This window’s `query_scripts` starts later. Skip here. | | | | | |
| 4 | `src/control_plane/registry.py:589-591` | `--version` default `None` for gaussian; script `--version` required. Relies on UI `auto_default="date_version"`. A non-UI POST with no version omits the flag. | Required for gaussian, same as the script. | API run `{"subcommand":"gaussian","logs":["logs/a_fusion.jsonl"]}`. argparse missing `--version`. | Med | 88 | `required=True` on version for gaussian. |
| 5 | `src/control_plane/registry.py:751` | `analysis.daily_crypto_structure` artifacts `btc_daily_structure.csv` (repo root). Default `--output` is that same cwd path. | Write under `results/` or `logs/` and list that glob. | Run the command. CSV lands in repo root; artifact matcher may miss it if cwd differs. | Low | 80 | Default `results/btc_daily_structure.csv`. |

Need to see:
- Resolved: `sl_tp_comparator._cli` default `"UNKNOWN"` no choices (`:677`); `auto_train_from_opportunities.py:224-226`; `train_pipeline.py` gaussian `--logs`/`--version` required (`:57-61`).
- `tv_forensic.capture` `--from`/`--to` flags match `capture_tv.py:568-569`. Not a finding.
- Packet-1 names above line 526: `_KNOWN_INSTRUMENTS`, `CommandSpec`, `ArgSpec`.

High tests (**unverified**):

```python
def test_sl_tp_default_instrument_merges():
    from control_plane.registry import command_map, merge_command_args
    spec = command_map()["analysis.sl_tp_comparator"]
    merge_command_args(spec, {"csv": "data/x.csv"})  # must not raise

def test_auto_train_schema_has_trace_and_analysis_ids():
    from control_plane.registry import command_map
    keys = {a.key for a in command_map()["training.auto_train"].args_schema}
    assert {"trace_id", "analysis_id"} <= keys

def test_train_pipeline_gaussian_requires_logs():
    from control_plane.registry import command_map, merge_command_args
    spec = command_map()["training.train_pipeline"]
    try:
        merge_command_args(spec, {"subcommand": "gaussian"})
        raised = False
    except ValueError:
        raised = True
    assert raised
```

## PACKET C-0097#3/3

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/registry.py:1134-1137` | `knowledge.rag_index` only `--rebuild` default `False`. `rebuild=False` builds `[python, scripts/rag_index.py]`. `scripts/rag_index.py` with empty argv prints the docstring and **returns** (exit 0). | Either require a subcommand (`index`/`query`/…) or treat a no-op run as failure. | Click the command with Rebuild off. Job status succeeded, index unchanged. | High | 94 | Default `--rebuild` true for this command, or add required positional `index`. |
| 2 | `src/control_plane/registry.py:869-874` | `data.historical_fetcher` `pair`/`start`/`end` default `None`, not required. Script: `--pair --timeframe --start --end` all required (`historical_fetcher.py:607-610`). Timeframe default `"M15"` is the one field the spec does fill. | Mark pair/start/end required (unless `--all-pairs`). | Fetcher with only `--all-pairs` false. argparse missing `--pair`. | High | 90 | `required=True` on pair/start/end; if `all_pairs`, skip pair. |
| 3 | `src/control_plane/registry.py:900-902` | `data.fetch_alphavantage` `--config` default `configs/production/v1_multi_2026_03.json` (script has the same stale default). Control plane always passes it. ACTIVE_VERSION is `v2_multi_2026_04`. | Default the active production file, or omit `--config` and let the fetcher resolve ACTIVE_VERSION. | Fetch EURUSD from the UI. Uses v1 config for API key/defaults, not the live version. | Med | 88 | Default `None` or read `ACTIVE_VERSION`. |
| 4 | `src/control_plane/registry.py:898` vs script | Spec `--out` default `"data"`. Script default `None` → `data/alphavantage`. Control plane always passes `--out data`. | Same output directory as the script, or document the override. | Fetch writes `data/*.csv` instead of `data/alphavantage/`. | Med | 85 | Default `None` so the script path wins, or default `data/alphavantage`. |
| 5 | `src/control_plane/registry.py:928` | Same `--out data` override vs hummingbot script `data/hummingbot`. | Same as above. | Crypto fetch lands in `data/` not `data/hummingbot/`. | Med | 85 | Default `None` or `data/hummingbot`. |
| 6 | `src/control_plane/registry.py:994-998` | `training.train_bitnet` `--csv` kind=list default `[]` (flag omitted); `--out` default `model.json` (cwd). Script `--csv` nargs="+"; `--out` default `None`. | Require csv paths; write under `models/`. | Train BitNet with empty csv. argparse / cwd `model.json`. | Med | 86 | `required=True` on csv; default out `models/bitnet/model.json`. |
| 7 | `src/control_plane/registry.py:1141-1148` | Enrichment `quickstart_notes=_QUICKSTART_NOTES_BY_COMMAND.get(spec.id, ())` — missing ids become `()`, not `spec.quickstart_notes`. Harmless today: the only inline notes (`data.unified_data_builder`) are also in the dict. | Fall back to `spec.quickstart_notes`. | A later CommandSpec with inline notes and no dict row loses them. | Low | 82 | `.get(spec.id, spec.quickstart_notes)`. |

Need to see:
- Resolved: `rag_index.py:122-125` empty-argv return; `historical_fetcher.py:607-610`; alphavantage/hummingbot `--out`/`--config`; `_KNOWN_INSTRUMENTS` (still FX-only, used at `:947`).
- `CommandSpec`/`ArgSpec` constructors (unresolved graph names).
- `scripts/rag_index.py` `cmd_index` always indexes (`rebuild or True` at `:38`) — only reached when `--rebuild` is actually passed.

High tests (**unverified**):

```python
def test_rag_index_default_run_is_not_a_silent_success():
    from control_plane.registry import command_map, merge_command_args, build_command_line
    spec = command_map()["knowledge.rag_index"]
    cmd = build_command_line(spec, merge_command_args(spec, {}))
    assert "--rebuild" in cmd or any(p in cmd for p in ("index", "query"))

def test_historical_fetcher_requires_pair_and_dates():
    from control_plane.registry import command_map, merge_command_args
    spec = command_map()["data.historical_fetcher"]
    try:
        merge_command_args(spec, {})
        raised = False
    except ValueError:
        raised = True
    assert raised
```

## PACKET C-0077

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/charts/chart_series.py:229-230` then `chart_api.py:289-299` | On corpus-load failure, `corpus_sha256` becomes `"UNRESOLVED: …"` (truthy). `_resolver_states_full` passes that string into `load_cached_track`, which treats it as a real sha (`if not corpus_sha256` is false) and returns `UNAVAILABLE:not_cached`. | A failed pin must take the `UNAVAILABLE:no_corpus_sha` path (or a dedicated `UNRESOLVED` source). Spec: every miss visible and honest. | SSOT load raises. Legend/source says `not_cached` rather than “sha unresolved”. | Med | 90 | If `corpus_sha256` starts with `UNRESOLVED`, pass `None` into `load_cached_track`. |
| 2 | `src/charts/chart_series.py:238` | `clock_id = _c2.clock.clock_id if _c2.clock else None`. Missing clock is silent `None`. Sister fields use `UNRESOLVED: {exc}`. Pin docstring: every field records WHY it is absent. | `clock_id = "UNRESOLVED: no clock on corpus"` (or similar) when `clock` is missing. | Admitted corpus with `clock=None`. Pin shows blank clock, looks like “UTC with no id” not “unresolved”. | Med | 91 | Branch on `_c2.clock is None`. |
| 3 | `src/charts/chart_api.py:115-121` (packet snapshot) | `_parse_iso` uses `datetime.fromisoformat`; `ValueError` → `None`. `"…Z"` and other legal wire stamps fail closed-as-absent. Callers (`chart_payload` start/end) then take the default tail window with `ok: True`. | Fail visibly on unparseable bounds, or accept `Z` / space stamps. Live source already wraps `UTC_CALENDAR.wall` — packet snapshot does not. | `start=2026-07-28T03:45:00Z`. Window ignored; chart shows the tail and looks successful. | Med | 84 | Parse `Z`; if both bounds fail, return `ok: False` with the raw strings. |
| 4 | `src/charts/chart_series.py:220` | `config_hash = get_prod_metadata().get("config_hash")` can be `None` with no `UNRESOLVED` reason when metadata loads but the key is missing. | Record why the hash is absent. | Metadata dict without `config_hash`. Pin shows null hash, same as “not yet read”. | Low | 80 | `or f"UNRESOLVED: missing config_hash"`. |

Need to see:
- Resolved: `_cache_key` is `(path, mtime_ns, size)` — instrument is not in the key; `_corpus_path` embeds the symbol so a normal dashboard load is unique. `CandleLoader.stream` yields `strptime` naive timestamps (`ohlcv_schema.py:187`).
- Unresolved: `states.csv` timestamp string vs `ts.isoformat()` (`load_cached_track:272`). If the cache writer uses a different ISO shape, every bar is `RESOLVER_UNAVAILABLE` while status is `ok`.
- `?.stream[2]` is `CandleLoader.stream`.
- Live `_parse_iso` differs from this packet (`UTC_CALENDAR.wall`). This review is the packet snapshot.

High issues: none.

## PACKET C-0079

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/charts/chart_api.py:126-127` | Missing `trades_path` returns `[]`. `chart_payload` still `ok: True` with `"trades": []`. Spec: missing run artifacts fail CLOSED and VISIBLY (F-079 class). `_iter_run_dirs` admits summary-only runs (no trades file). | Return a visible trades status (`missing_file` / `unreadable`) beside the list, or fail the payload. | Run dir with `{INSTR}_summary.json` only. Chart looks like “zero trades this window”. | High | 92 | `{"trades": [], "trades_status": "UNAVAILABLE:no_trades_csv"}` (keep `ok` if you must). |
| 2 | `src/charts/chart_api.py:165-166` | Missing `events_path` → `[]` pins. Engine track in `chart_payload` already becomes `unavailable("no events.jsonl")`; pins stay a quiet empty list. | Same visible status for pins. | Events file deleted after the run. Ribbons say UNAVAILABLE; pin lane looks empty-by-design. | Med | 88 | `event_pins_status` sibling field. |
| 3 | `src/charts/chart_api.py:175-176` | `JSONDecodeError` on a line `continue`s. A truncated last JSONL line is dropped with no warning. | Count/skip-visible, or fail the pin list. | Half-written last event line. That event never appears; payload still ok. | Low | 82 | Increment a `pins_skipped` counter in the payload. |
| 4 | `src/charts/chart_series.py:164-166` | Inclusive window compares `c.timestamp` to `start`/`end`. Mixed naive vs aware raises `TypeError` (not caught). `_parse_iso` can produce aware stamps (`…+00:00`); loader candles are naive `strptime`. | Compare in one clock, or catch and return a visible error. | `end=2026-08-01T00:00:00+00:00` with naive M15 bars. Request 500s. | Med | 83 | Normalize both sides with the same calendar, or catch `TypeError`. |

Need to see:
- `_STATE_EVENT_KINDS` (`chart_api.py:42`) — substring prefilter then exact `event` match. Fine.
- `_root` / `run_meta` (trivial, omitted).
- `list_runs` skipping unreadable manifests is documented at `:58`; not filed.
- `_read_trades` `instrument` is unused; path is already `{instrument}_trades.csv`. Not filed.

High test (**unverified**):

```python
def test_chart_payload_missing_trades_is_visible(tmp_path, monkeypatch):
    # arrange a RunContext whose trades_path does not exist, summary does
    from charts.chart_api import chart_payload
    payload = chart_payload("XAUUSD", run_id="run_fake")
    assert payload.get("trades_status") or payload.get("ok") is False
```

## PACKET C-0086#1/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/server.py:1344` | `loadModelVersions` `.catch` only `console.warn`. Status cards stay `"…"`. Spec / chart_api: failures visible, not silent-gap. | `showError` on the status pane (same pattern as `loadStatus`). | `/api/model_versions` 500. Gaussian/Zone/RR/TradeNet keep ellipsis with no banner. | Med | 90 | `showError('status-error', …)` in that catch. |
| 2 | `src/control_plane/server.py:1283-1287` | Instrument fetch failure still calls `cb()`. Empty `<select>` then `value\|\|'EURUSD'` in later loaders. Dashboard `KNOWN_INSTRUMENTS` includes XAUUSD; this HTML hardcodes EURUSD. | Surface the fetch error; do not silently switch the book to EURUSD. | `/api/instruments` down, then Opportunities tab. Queries EURUSD logs on a gold book. | Med | 87 | Show error; do not invoke `cb` until a real instrument exists. |
| 3 | `src/control_plane/server.py:1002` | Dashboard loads Chart.js from `cdn.jsdelivr.net`. Control plane is localhost-only, no TLS on the app itself; charts depend on a third-party CDN. | Ship a local Chart.js, or degrade with a visible “charts unavailable”. | Offline operator. Tabs render; canvases stay blank with no banner. | Low | 78 | Vendor the script under `src/control_plane/static/`. |

Need to see:
- Names above line 995 of `trading_dashboard_html` (the method is only this HTML string).
- `/api/model_versions` payload keys (`gaussian`, `feature_cluster_similarity`, `rr_model`, `tradenet`) — assumed from this JS; not re-traced in this packet.
- F-038 (KNOWN): not re-reported.

High issues: none in this window (promote + trained_at cell are in #2).

## PACKET C-0086#2/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/server.py:1570` | `innerHTML` cell is `'<td>'+(b.trained_at\|\|'').slice(0,10)\|\|'—'+'</td>'`. `+` binds tighter than `\|\|`, so the value is always `'<td>'+slice` (truthy) and the `'—'+'</td>'` branch never runs. **Every** backtest row’s last cell is an unclosed `<td>` with no `</td>`. | `'<td>'+(((b.trained_at\|\|'').slice(0,10))\|\|'—')+'</td>'` | Phase-5 row with or without `trained_at`. Table HTML is malformed; date column swallows following cells. | High | 97 | Parenthesize, then append `'</td>'`. |
| 2 | `src/control_plane/server.py:1391-1399` | `promoteModel` POSTs `/api/promote_model` and flips gaussian registry `active` (see C-0087). Dashboard spec: read-only disk API. Agent/CP spec: ConfigValidator / PromotionManager / ShadowPromotionGate are not bypassed. | Promote through `PromotionManager` + approved `ValidationReport`, or drop the button. | Click Promote on a MARGINAL gaussian row. Registry `active` flips with no validation report. | High | 93 | Remove the button, or call the governed promote path. |
| 3 | `src/control_plane/server.py:1409` | `Math.round(v*1000)/10` then y-axis `max:60`. Win rate >60% is clipped. Duplicate `ticks` key drops the `%` callback. | Autoscale; keep one `ticks` object. | Session win rate 0.72 → bar hits the ceiling at 60. | Low | 85 | Drop `max:60`; merge ticks. |
| 4 | `src/control_plane/server.py:1448-1451` | Any outcome other than `TP_HIT`/`SL_HIT` is badge `TMO`. | Distinct badge per outcome (`TIMEOUT`, unknown). | Outcome `OPEN` / `EXPIRED`. Shown as Timeout. | Low | 80 | Explicit branch per known outcome. |

Need to see:
- Resolved: live HTML at `server.py:1570` matches the packet (malformed cell still present).
- `promote_model_payload` body in C-0087.
- F-038 KNOWN: not re-reported.

High tests (**unverified**):

```python
def test_backtests_trained_at_td_is_closed():
    from control_plane.server import ControlPlaneAPI
    html = ControlPlaneAPI(None).trading_dashboard_html()
    assert "'<td>'+(b.trained_at||'').slice(0,10)||'—'+'</td>'" not in html
    assert "slice(0,10)" in html and "</td>" in html.split("trained_at")[1][:120]

def test_dashboard_html_promote_calls_governed_path():
    from control_plane.server import ControlPlaneAPI
    html = ControlPlaneAPI(None).trading_dashboard_html()
    assert "promoteModel" not in html  # current code contains it → fail
```

## PACKET C-0087

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/dashboard_api.py:500-534` | `promote_model_payload` reads `gaussian_registry.json`, sets `active` flags, `os.replace`. No `ConfigValidator`, `PromotionManager`, or `ShadowPromotionGate`. Module docstring: read-only, no `src.*` imports. | Do not write production model identity here, or require an approved ValidationReport. | POST `{version: "v5_auto_2026_06_eth"}`. That version becomes active for runtime consumers of the registry. | High | 95 | Delete this write path from the dashboard, or delegate to `PromotionManager`. |
| 2 | `src/control_plane/dashboard_api.py:1350` | `from src.agent.groq_client import GroqClient`. setuptools `packages.find where=["src"]` exports `agent`, not `src.agent`. `findings_synthesizer` imports `agent.groq_client`. | `from agent.groq_client import GroqClient`. | Explain Model on the dashboard. `ModuleNotFoundError: src.agent` → `ok: False`. | High | 90 | Fix the import. **Unverified by running.** |
| 3 | `src/control_plane/dashboard_api.py:541-556` | `_promote_registry` sets `active=False` on **every** dict value, including `_meta`. `promote_model_payload` skips `key.startswith("_")`. No try/except around the write. | Skip meta keys; fail closed on write errors like the gaussian helper. | Zone-gate registry with `_meta: {…}`. Promote writes `_meta.active: false`. | Med | 88 | Reuse the `_` skip; wrap write in try/except. |
| 4 | `src/control_plane/report_api.py:260-313` | `llm_analysis` loads `.env`, POSTs raw `excel_context` (stdout/stderr/artifacts) to Groq with no redact, no circuit breaker, no `logs/agent_llm_requests.jsonl`. Parallel `GroqClient.chat` redacts, logs, and trips a breaker. | Use `GroqClient` (redact + log + breaker) or copy those three behaviours. | Run report whose stdout contains a key matching redact patterns. Key is sent in the JSON body. | Med | 86 | Call `GroqClient.chat` after `_build_excel_context`. |
| 5 | `src/control_plane/report_api.py:261-263` vs `:23-26` | `_env_required` raises `ConfigKeyMissingError` if the name is absent; the `if not api_key` empty-string branch is only reachable when the var is set to `""`. Fine. Not a finding. | | | | | |

Need to see:
- Resolved: `GroqClient.chat` redacts and logs (`groq_client.py:210-212`, `:187-193`); `pyproject.toml` `where = ["src"]`; `_env_required`.
- Trivial wrappers `promote_zone_gate_payload` / `promote_rr_payload` / `promote_tradenet_payload` all call `_promote_registry` (same meta-key bug).
- F-038 KNOWN: not re-reported.

High tests (**unverified**):

```python
def test_promote_model_payload_refuses_without_validation_report(tmp_path, monkeypatch):
    from control_plane import dashboard_api as d
    monkeypatch.setattr(d, "GAUSSIAN_REGISTRY", tmp_path / "gaussian_registry.json")
    (tmp_path / "gaussian_registry.json").write_text('{"v_x": {"active": false}}', encoding="utf-8")
    out = d.TradingDashboardAPI().promote_model_payload("v_x")
    assert out["ok"] is False  # current code ok True → fail

def test_explain_model_imports_agent_groq_client():
    import inspect, control_plane.dashboard_api as d
    src = inspect.getsource(d.TradingDashboardAPI.explain_model_payload)
    assert "from agent.groq_client import GroqClient" in src
```

## PACKET C-0088

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/control_plane/dashboard_api.py:240-246` | `_read_json(KILL_SWITCH_FILE)` returns `None` on any error. Then `ks` stays `tripped: False`. Status tab renders **SAFE**. Fail-open on the kill switch. | Unreadable/missing kill-switch file must not display SAFE (visible UNRESOLVED / assume tripped). | Truncated `logs/kill_switch_state.json`. Header badge SAFE while the file is junk. | High | 94 | If `raw_ks` is not a dict, set `tripped=True` or `status=UNRESOLVED` and show that. |
| 2 | `src/control_plane/dashboard_api.py:208-230` | “Active model” is the lexicographically last `models/{instrument}/` directory + last `gaussian_*.json`. `promote_model_payload` writes `gaussian_registry.json` `active`. Status ignores the registry. `except Exception: pass` swallows lookup failures. | Active version = registry `active: true` (same object Promote mutates), with a visible error on failure. | Promote `v5_auto_2026_01` in the registry; a newer folder `models/EURUSD/run_zzz/` still drives Status. | High | 93 | Read `GAUSSIAN_REGISTRY` the way `_gaussian_model_version` already does. |
| 3 | `src/control_plane/dashboard_api.py:204-206` | Missing `ACTIVE_VERSION` file → `active_config = "unknown"` (only `FileNotFoundError`). Other IO errors propagate. Silent stand-in vs UNRESOLVED. | `UNRESOLVED: {exc}` (chart pin pattern). | Delete `configs/production/ACTIVE_VERSION`. Status shows `unknown` as if it were a version name. | Med | 88 | Catch `OSError`, prefix `UNRESOLVED`. |
| 4 | `src/control_plane/dashboard_api.py:266-267` | Trades-CSV read `except Exception: pass` → `trades_last_24h = 0`. Looks like a quiet book. | Surface `trades_last_24h_status`. | Locked/partial CSV. Status “Trades (24h) = 0”. | Med | 90 | Keep the count and an error string. |
| 5 | `src/control_plane/dashboard_api.py:156-158` | Latest trades CSV = sorted `results/run_*/{instrument}_trades.csv` (any `run_*` folder). Packet `_iter_run_dirs` requires suffix `_{instrument}`. Status 24h count can read another instrument’s run dir if that file name exists there. Live `_iter_run_dirs` also walks nested runs; this helper does not. | Same membership rule as `_iter_run_dirs`. | `results/run_20260101_XAUUSD/EURUSD_trades.csv` (misplaced). EURUSD 24h uses that file if it sorts last. | Med | 80 | Glob `results/run_*_{instrument}/{instrument}_trades.csv`. |
| 6 | `src/control_plane/dashboard_api.py:38-43` | `_read_json` returns `None` on any error. Callers treat that as empty/missing, same as a file that was never written. | Distinct unreadable vs absent where the value is load-bearing (kill switch, summary). Covered for kill switch in #1. | | | | |

Need to see:
- Resolved: `_iso_now` is timezone-aware UTC (`:181-182`). Naive `opened_at` is labeled UTC (`:260-261`).
- Packet `RunContext.__init__` / `_iter_run_dirs` differ from live (live takes `run_id`, walks one extra directory). Review is the packet snapshot.
- F-038 KNOWN: not re-reported.

High tests (**unverified**):

```python
def test_status_payload_corrupt_kill_switch_is_not_safe(tmp_path, monkeypatch):
    from control_plane import dashboard_api as d
    p = tmp_path / "kill_switch_state.json"
    p.write_text("{", encoding="utf-8")
    monkeypatch.setattr(d, "KILL_SWITCH_FILE", p)
    ks = d.TradingDashboardAPI().status_payload()["kill_switch"]
    assert ks.get("tripped") is True or ks.get("status") == "UNRESOLVED"

def test_status_payload_active_model_follows_registry(tmp_path, monkeypatch):
    from control_plane import dashboard_api as d
    reg = tmp_path / "gaussian_registry.json"
    reg.write_text('{"v_old": {"active": true, "metrics": {"corr_expected_rr": 0.1}}}', encoding="utf-8")
    monkeypatch.setattr(d, "GAUSSIAN_REGISTRY", reg)
    monkeypatch.setattr(d, "MODELS_DIR", tmp_path / "models")
    (tmp_path / "models" / "EURUSD" / "zzz").mkdir(parents=True)
    (tmp_path / "models" / "EURUSD" / "zzz" / "gaussian_v_new.json").write_text("{}", encoding="utf-8")
    payload = d.TradingDashboardAPI().status_payload("EURUSD")
    assert payload["active_model_version"] == "v_old"
```

STATUS: DONE

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: T-grok-009 C_batch06 semantic review (read-only)
Decision/Output: Nine packet sections reviewed from source; reply printed here only (no reply-file write, no commands). High: CP catalog overrides CRT JSON; FX-only instrument list; from-report drops data-dir; risk_pct % vs fraction; missing inout.runner; sl_tp UNKNOWN; auto_train missing trace/analysis ids; rag_index silent success; missing trades look like zero; broken trained_at `<td>`; dashboard promote bypasses gates; `src.agent` import; kill-switch fail-open; status “active” ≠ registry.
Belief Update / ROI / Goal: Goal: honest control-plane/dashboard semantics. Belief: several catalog defaults change engine/CLI behaviour and two dashboard writes fail open. Knowledge ROI: high. Action: user decides whether to implement.
Open Questions: `states.csv` vs `isoformat()` alignment (C-0077); `from src.agent.groq_client` ImportError not executed.
Next Step: none in this session (no edits authorized).
---

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
