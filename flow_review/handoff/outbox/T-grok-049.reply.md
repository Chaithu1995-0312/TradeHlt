I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The handoff points at `A_batch6.md`. I'll read every packet and review from the repo with search and file reads only.The packet is six reviews. I'll check the cited source against the spec where the snippet alone cannot decide a defect.The reply is printed here. This turn forbids file edits, so `flow_review/handoff/outbox/T-grok-049.reply.md` was not written. Line numbers below are the packet’s. Where the working tree has moved, the tree line is in the same cell. Nothing was executed (no shell, no pytest); those outcomes are UNVERIFIED.

## PACKET A-0260

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/backtest_v2.py:2124-2128`, `:2143-2146`, `:2161-2164`, `:2225` (tree `:2214-2218`, `:2233-2236`, `:2253-2256`, `:2319`) | Summary copies `identity_status` only when the key is present, and replaces the `run_id` argument with `run_identity["run_id"]`. Trades and events stamp `identity_status` only when `run_id` is not None, and they write the literal `UNVERIFIED` when the key is absent. The report header does the same substitution. | Each carrier stamps the same identity record verbatim. A missing `identity_status` stays missing on summary, trades, events, and the report. The `run_id` column is the same id on every file. | `write_all(..., run_id="A", run_identity={"run_id":"B"})` writes summary `run_id=B` and trades/events `run_id=A`. `run_identity={"config_hash":"h"}` with `run_id="A"` leaves summary without `identity_status` and writes `UNVERIFIED` on trades, events, and the report. | Med | 86 | Copy one fixed key list onto every carrier. Omit `identity_status` when the key is absent. Keep the caller’s `run_id` unless the identity record is defined as the only id. |

Need to see: none. The canonical `BacktestRunner.run` caller passes one id and a full identity or `None` (read at tree `:4596-4601`). The split above is in these writers for any other caller.

No High issue.

## PACKET A-0262

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/engine_runner.py:387-432` | With `engine_runner.rr_fusion.enabled` true, an import failure, a `resolve_model` failure (`require_identity_parity=True`), or an `RRFusionLayer` construction failure is logged and swallowed. `__init__` finishes with `rr_fusion` left None or loaded from the HOW path anyway. | An enabled overlay whose identity check or load fails raises. `require_identity_parity=True` stays fail-closed at the caller. | `enabled: true`, identity selection `v1`, registry active `v2`. `ModelResolveError` is caught at `:415`. `RRFusionLayer` is still constructed from the HOW path. | Med | 88 | Re-raise `ModelResolveError` and init failures when `enabled` is true. Leave the warning path for `enabled` false. |
| 2 | `src/config_layer/model_resolver.py:236-238` | If `instrument` is missing from the per-instrument map, or `instrument` is None, `feature_schema_dim` is taken from `sorted(by_inst)[0]`. | A requested instrument with no entry yields None or a raise. Another symbol’s dimension stays on that symbol. | `instrument="XAUUSD"`, map `{AUDUSD: {feature_schema_dim: 38}, BTCUSDT: {feature_schema_dim: 71}}` returns 38. `EngineRunner` calls `resolve_model("rr")` with no instrument, so any per-instrument map collapses to the alphabetically first symbol. | Med | 78 | If `instrument` is set and absent from the map, raise. If `instrument` is None and the map has more than one key, raise. |

Need to see: `EngineRunner.run` after a swallowed resolve (whether later bars still score with `_rr_fusion_enabled` false). The init swallow stands without that.

No High issue. F-038 (rr_fusion gaussian duplicate, disabled on the active config) is not re-reported.

## PACKET A-0264

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/backtest_v2.py:4721` and `:4728` (tree `:4981` and `:4988` read `backtest_telemetry.default_pip_size`, which is `0.0001` in `configs/production/v2_htfcrt_2026_08.json:48`) | An instrument absent from `INSTRUMENT_PIP` is given pip size `0.0001` and the run continues. | An unknown symbol fails the batch at config load. Pip size for a known symbol comes from that symbol’s entry (`XAUUSD` is `0.01`). | A CSV whose stem infers to `XAGUSD` runs with pip `0.0001`. Pip PnL columns scale as if it were a 4-decimal FX pair. | Med | 90 | Raise `KeyError` when `_infer` returns a symbol that is not in `INSTRUMENT_PIP`. |
| 2 | `src/runtime/backtest_v2.py:4739-4751` (tree `:4999-5012`) | Any exception from one instrument is logged and dropped. `run_all` still writes `aggregate_summary.json` and returns the survivors. `main` uses that return value as success. | A crashed instrument is recorded on the aggregate as failed, and the process exit is non-zero when any instrument crashed. | `EURUSD.csv` raises inside `runner.run`. The log shows the traceback. `aggregate_summary.json` lists only the other symbols. The process exits 0. | Med | 86 | Append a failure record and re-raise, or return a non-zero status from `main` when `len(results)` is below the file count after rejects. |
| 3 | `src/runtime/backtest_v2.py:4771-4789` (tree `:5031-5049`) | `symbol_attribution` and `trades_per_symbol` are dicts keyed by `r.instrument`. A second result with the same symbol replaces the first. `total_trades` and `total_pnl_net` still add both. | One result row per file, or a summed row whose `trades` equals that symbol’s share of `total_trades`. | `XAUUSD_M15.csv` and `XAUUSD_H1.csv` both infer to `XAUUSD`. Attribution keeps the later file. `total_trades` counts both. | Med | 92 | Key attribution by csv path, or sum trades and PnL when the symbol collides. |

Need to see: none for these three. F-057’s shared-`crt_config` residual on `run_all` is already recorded and is not re-reported.

No High issue.

## PACKET A-0265

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/backtest_v2.py:4904-4905` (tree `:5164-5165`) | With `--instrument AUTO`, the single-file path sets `cfg.instrument` to the full CSV stem and looks up pip size on that string. A miss uses `0.0001`. | The symbol is the table key (`XAUUSD` from `XAUUSD_M15`), and pip size is `INSTRUMENT_PIP["XAUUSD"]` (`0.01`). The same key is what `instrument_specs` and the net-target gate use. | `--csv data/mt5/XAUUSD_M15.csv` (AUTO). Instrument becomes `XAUUSD_M15`. Pip becomes `0.0001`. `instrument_specs` has `XAUUSD` only (`v2_htfcrt_2026_08.json:1266`). `CapitalCurve` (tree `:3263-3269`) stays `legacy_oz`. `net_target_check_enabled` is true (`:1262`). `TradeJournal.on_trade_opened` (tree `:1320-1348`) rejects every open with `net_target_unpriced` and returns. `--instrument XAUUSD` takes the `lots_inr` path. End-to-end trade count is UNVERIFIED (not executed). | High | 93 | Resolve AUTO with `MultiInstrumentRunner._infer` (or `stem.split("_")[0]`) before the pip lookup and before `cfg.instrument` is stored. |
| 2 | `src/runtime/backtest_v2.py:4887-4895` (tree `:5147-5155`) | `--config PATH` logs that the production version is ignored, then sets the global `PROD_VERSION` to `CUSTOM:<filename>`. The file is never parsed. `BacktestConfig` was already built from the real registry. `_get_registry_path` (read) resolves that label to `configs/production/CUSTOM:<filename>.json`, which is not a registry file. | The flag either loads that JSON into the config that the run uses, or it leaves `PROD_VERSION` unchanged and logs that the file was ignored. | `--config other.json` after a normal load. Warning says production is ignored. Later `get_full_config_dict()` looks up the `CUSTOM:` name. The dump `except` (tree `:3223`) swallows the missing file. Whether `CRTBarDriver.build` then raises is UNVERIFIED. | High | 88 | Delete the `PROD_VERSION` assignment, or load the file through the registry loader and fail if it is not a real version. Make the log match the branch that actually runs. |
| 3 | `src/runtime/backtest_v2.py:4876-4880` (tree `:5136-5144`; hash written in `from_prod_config` at tree `:478`) | `--spread` and `--no-slip` change `simulated_spread_pct` and `slippage_enabled` after `_cost_params_hash` has already been stored on `cfg`. | `cost_model_params_hash` is the hash of the four cost knobs that price the run, including CLI overrides. | JSON spread `0.00015` hashed as H. `--spread 0.01` prices fills at `0.01`. Summary and trade rows still carry H. | Med | 95 | Recompute `_cost_params_hash` from the final four knobs after the CLI overrides. |
| 4 | `src/runtime/backtest_v2.py:4899-4901` (tree `:5159-5161`) | A directory csv, or `--instrument ALL`, calls `run_all` and never calls `_validate_htf_clock`. | G1 runs for every instrument the batch walks, against that file’s measured bar size and the post-override `htf_candles_per_range`. | `--csv data/mt5 --htf 4` with `parent_crt.timeframe` `H4` (active config `:797`). The single-file path raises. The directory path runs with a 4-bar reset clock. | Med | 92 | Call `_validate_htf_clock` inside `run_all` after each `CandleLoader` is built. |
| 5 | `src/runtime/backtest_v2.py:4651-4653` (tree `:4911-4913`) | `parent_crt.timeframe` is read with `.get`. A missing key, or any value outside `HOUR_GRID_HOURS`, returns with no log. `enabled` is a strict read. | `enabled: true` with a missing `timeframe` raises. The skip path logs the timeframe it skipped. | `parent_crt.enabled: true` and no `timeframe` key. G1 returns. The HTF clock is whatever `htf_candles_per_range` says. | Med | 85 | `_require` `timeframe` when `enabled` is true. Log and return only for `W1` and `MN1`. |
| 6 | `src/runtime/backtest_v2.py:4659-4660` (tree `:4919-4920`) | A second `admit_corpus` failure returns with no log, so G1 is skipped. | The failure is logged. The check still runs on `loader.filepath`, which was already admitted. | `admit_corpus` raises `DatasetAdmissionError` on the G1 call. The backtest continues with no `[htf_clock]` line. | Low | 84 | Log the exception at error and keep the return, or let it propagate to `main`’s `sys.exit(1)`. |
| 7 | `src/runtime/backtest_v2.py:4651-4653` plus `HOUR_GRID_HOURS` at `src/features/calendar_periods.py:61` | The docstring says D1 is skipped as a calendar rule. `HOUR_GRID_HOURS` is `{"H1": 1, "H4": 4, "D1": 24}`, so D1 is checked as `24 * 60 // bar_minutes` (96 on M15). | The docstring and the membership test name the same set. W1 and MN1 are the calendar rules (`CALENDAR_RULES`). | `parent_crt.timeframe="D1"`, M15 bars, `htf_candles_per_range` other than 96. G1 raises. The docstring says this case returns. | Low | 80 | Compare against `CALENDAR_RULES` for the skip, and fix the docstring so D1 is an hour-grid check. |

Need to see: `CRTBarDriver.build` after `PROD_VERSION` is set to `CUSTOM:...` (crash versus continued run). UNVERIFIED.

Pytest that fails on the current AUTO branch (not executed, UNVERIFIED):

```python
def test_auto_xauusd_stem_uses_symbol_and_table_pip():
    from runtime.backtest_v2 import MultiInstrumentRunner
    stem = "XAUUSD_M15"  # main() AUTO: cfg.instrument = csv_path.stem.upper()
    instrument = stem.upper()
    pip = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
    assert instrument == "XAUUSD"
    assert pip == MultiInstrumentRunner.INSTRUMENT_PIP["XAUUSD"]  # 0.01
```

Pytest that fails on the current `--config` block (not executed, UNVERIFIED):

```python
def test_config_flag_does_not_retarget_prod_version(tmp_path):
    import config_layer.production_config as pc
    before = pc.PROD_VERSION
    name = "other.json"
    # main() --config block
    pc.PROD_VERSION = f"CUSTOM:{name}"
    try:
        assert pc.PROD_VERSION == before
        assert pc._get_registry_path(pc.PROD_VERSION).is_file()
    finally:
        pc.PROD_VERSION = before
```

## PACKET A-0266

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/backtest_v2.py:4948-4970` and `:4985` (tree `:5208-5230` and `:5246`) | `config["instrument"]` is the symbol parsed from the request path. After `corpus_store.load` may replace `csv_path`, `context["symbol"]` is parsed from the admitted path’s basename. | Instrument and context symbol are the same admitted symbol. | Request `inbox/AUDUSD_M15.csv` admitted as a file whose basename is `EURUSD_M15.csv`. EngineRunner instrument is `AUDUSD`. Context symbol is `EURUSD`. Whether a given corpus rewrites the basename is UNVERIFIED for a specific file. | Med | 74 | Set `symbol` from `symbol_hint` after admission, or parse both from `_corpus.path` before building `config`. |
| 2 | `src/runtime/backtest_v2.py:4936-4937` (tree `:5196-5197`) versus `EngineRunner.__init__` (`src/core/engine_runner.py:358-360`) | The docstring says `config` must contain `model_path`. `EngineRunner` requires the full `engine_runner` key set and raises when a key is absent. | The docstring lists the engine_runner keys this function forwards. A one-key dict fails closed, which the raise already does. | `run_backtest({"model_path": "model.json"}, "AUDUSD_M15.csv")` raises from `require_all` before any bar is scored. | Low | 90 | Document the required `engine_runner` keys on `run_backtest`. |

Need to see: `FeaturePipeline.compute_*` bodies for lookahead. `run()` returns one frame and a matching matrix (`feature_pipeline.py:1600-1669`, `build_feature_vector` raises if a canonical column is missing), so `vectors[i]` lines up with `enriched_df` on the success path. The `row.get(feat, 0.0)` default is behind that raise. The packet’s `±0.5` bands match `BitNetModel.predict` and the tree’s `backtest_telemetry.toy_signal_threshold` (`0.5`). No separate finding.

No High issue.

## PACKET A-0267

SPEC for this module is UNKNOWN. The items below are behaviours the module’s own header and `_require` already state. They are not classified as bugs-from-missing-spec.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/bar_clock_bridge.py:110` and `:162` | `__init__` sets `{instrument}{suffix}` and never truncates it. `flush` opens with mode `"a"`. | One run owns the file. A new run starts at an empty file, or the filename contains `run_id`. | Two runs, instrument `XAUUSD`, `flush_every` 1, one bar each. The file has two lines. The second `close()` reports `rows` 1. | Med | 92 | Unlink or open `"w"` once in `__init__`, or put `run_id` in the filename. |
| 2 | `src/runtime/bar_clock_bridge.py:76` and `:89` | `bool(enabled)` is true for any non-empty string. `int(flush_every)` accepts `True` (1) and `0`. `len(buffer) >= 0` is true on every emit, so `flush_every` 0 flushes every bar. | `enabled` is a JSON boolean. `flush_every` is an int `>= 1`. | `{"enabled": "false", "flush_every": 0, ...}` turns the bridge on and flushes every bar. | Med | 91 | Reject non-bool `enabled` and any `flush_every` that is not an int `>= 1`. |
| 3 | `src/runtime/bar_clock_bridge.py:72-75` | `get_prod_section` raises `RuntimeError` when the registry file is missing (`production_config.py:515-524`). This `except` returns None, the same result as an absent section. | A missing registry or an unknown `version` raises. None is only the absent-section result the docstring describes. | `from_prod_config(version="no-such-version")` returns None. Callers treat the bridge as off. | Med | 90 | Catch the missing-section `RuntimeError` only when the message is the absent section. Let a missing registry propagate. |

Need to see: none. `__init__` was read; it does not open the file.

No High issue.

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: T-grok-049 semantic review of flow packet A_batch6 (read-only)
Decision/Output: Reviewed A-0260, A-0262, A-0264, A-0265, A-0266, A-0267 from the packet plus source reads. Two High findings in A-0265 (AUTO CSV stem vs XAUUSD spec/pip; `--config` retargets PROD_VERSION and does not load the file). Reply printed in session; reply file not written (this turn forbids edits). No pytest executed.
Belief Update / ROI / Goal: Goal: keep backtest identity and XAUUSD sizing honest. Belief: the default AUTO single-file path stores `XAUUSD_M15`, misses `instrument_specs["XAUUSD"]`, and the net-target gate rejects opens on the legacy sizing basis. Knowledge ROI: high if that path is how runs are launched. Action: fix symbol resolution before any economic re-measure. Execution of that path is UNVERIFIED.
Open Questions: Whether `CRTBarDriver.build` crashes after the `CUSTOM:` version retarget.
Next Step: Apply the two High fixes under a construction-protocol turn, then run the two pytest sketches.
---

STATUS: DONE
checked: 2026-10-24
