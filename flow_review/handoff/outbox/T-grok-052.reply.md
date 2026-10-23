I'll read the handoff and follow it exactly, without editing any file.The packet file has six reviews. I'll check the reply format and the source behind the spots that look like real semantic mismatches.## PACKET A-0280

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/crt_construction_trace.py:396-419` | In `comparison_mode="independent"` it calls `resolve()` and then `resolve_metadata()` on the same bar. `resolve()` commits the result with `_update_memory` (`crt_state_resolver.py:2320`) before it returns. `resolve_metadata` then runs `_resolve_from_features` at that already-updated memory (`crt_state_resolver.py:1031`, `1064`). | `resolver.projected_site` is defined as the funnel at current memory before `resolve()`'s lifecycle work (`crt_state_resolver.py:992-1001`). Record that pre-commit site, or call `resolve_metadata` before `resolve()`. | Memory is `RANGE`. This bar's features resolve to `SWEEP` through the HTF founding branch. After `resolve()`, memory is already `SWEEP`, so the second funnel cannot take that founding branch. `resolver.projected_site` is a post-transition site such as `funnel_displacement` or `sticky_hold`. | Med | 92 | Call `resolve_metadata` before `resolve()`, or snapshot `current_state` and restore it around the projection. |
| 2 | `src/runtime/crt_construction_trace.py:399-405` and `src/features/crt_state_resolver.py:729-778` | Any exception from `resolve()` is stored as `ontology_state=None` / `RESOLVER_ERROR` and the backtest continues. On `htf_range`, `resolve()` has already pushed this bar's OHLC (`:729`) before the missing-`when` check raises (`:776-778`). `candle_index` is not incremented. `resolve_metadata` is called with `enforce_required_when=True`, so the same gap raises again and `resolver.missing_when` / `resolver.supply_ok` stay `None`. | A failed observation must not stay in the resolver buffer. Record the missing names (`enforce_required_when=False`) or roll the OHLC push back before continuing. | A feature dict that omits a required `when:` feature such as `retest_flag`. This row is `RESOLVER_ERROR`. The next complete bar's range is built on a buffer that contains the failed bar, with `candle_index` one short. | Med | 88 | Push OHLC only after the supply check, or pop it in the `except`. Pass `enforce_required_when=False` and keep `missing_when`. |

Need to see:
- Resolved by read: `resolve()` (`crt_state_resolver.py:679-952`), `_resolve_from_features` (`:1641-1831`), `_update_memory` (`:2307-2320`), `_write` (`crt_construction_trace.py:529-532`), and the caller at `backtest_v2.py:3764-3777`. `candle.timestamp` is passed through; `engine=` is accepted. The packet excerpt starts `emit` at line 328; in the current file `emit` starts at line 353 and adds `comparison_mode == "shared_only"` plus schema-3 `_shared_fields`. Those branches do not remove findings 1 or 2. `shared_only` skips `resolve()` entirely.
- `GuardRec` is a dataclass (`crt_baseline_trace.py:75`), so `dataclasses.asdict` on `gate_hooks.guards` matches the producer. Not filed.
- `resolve_metadata` restores `_last_funnel_site`, `_last_injection_site`, and `last_resolver_evidence`. Not filed as a mutation of the next `resolve()`.

High issues: none.

## PACKET A-0281

no findings

Need to see:
- Resolved by read of the omitted `reset_bar` (`crt_fail_reason_counters.py:53-57`): it clears `state_before`, `state_after`, and `action` only. It does not call `record_guard`. The inferred chain is not this function's call path. The module states that aggregates are run-level.
- `process_candle` (`crt_engine_v2.py:3889-3897`) calls `reset_bar` then `record_guard` only through `_trace_guard`. `record_guard` does not append to `guards`. Leaving `guards` uncleared does not mix bars. Not filed.
- `result is True` mapping to `PASS`, and a falsy `failure_reason` mapping to `UNKNOWN_FAIL`, match the counter's own contract. Not filed.

High issues: none.

## PACKET A-0282

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/exit_model_band.py:73-76` | After a successful `run()`, it loads every `{instrument}_trades.csv` under `tmp_dir` and recomputes the oracle from the newest file. `_write_trades` writes nothing when the journal has no rows (`backtest_v2.py:2225-2227`). | Recompute from the ledger this run wrote. No file from this run means an empty ledger. | `compute_exit_model_band` runs close-only first and that run writes `XAUUSD_trades.csv` with one `+2.5R` trade. The intrabar run closes zero trades and writes no csv. Intrabar PF, expectancy, win rate, and trade count are taken from the close-only file. `inflation_ratio` is then `1.0` with no zero-PF note. | High | 93 | Record the path `_write_trades` returns. If it is empty, pass `[]` to the oracle. Do not glob an older file. |
| 2 | `src/runtime/exit_model_band.py:84-90` | `pf`, `expectancy`, `win_rate`, `trade_count`, and `total_return` come from `metrics_oracle.recompute` on the parsed R column. `max_drawdown` is `m.max_drawdown_pct` from the runner. `_read_rr` drops any non-numeric cell (`:44-45`). | The function's own docstring says the returned metrics are oracle-recomputed from that ledger. Drawdown should use the same rows, or the field should be named as the runner's equity drawdown. | A trades csv whose second row has `pnl_rr_net="n/a"`. That trade is absent from PF and `trade_count`. `max_drawdown` still comes from the equity curve that included it. | Low | 86 | Pass the runner equity curve into `recompute` and return `res.max_drawdown_pct`, or stop dropping unparseable rows. |

Need to see:
- Resolved by read: `profit_factor([])` is `0.0` (`metrics_oracle.py:49-50`). A truly empty ledger makes `inflation_ratio` `None`. Finding 1 hides that case. `TRUST_INTRABAR_TOUCH` is read in `CRTEngine.__init__` (`crt_engine_v2.py:3058-3062`); `_run_one` sets it before `run()` and restores it in `finally`. Not filed.
- `max_drawdown_pct` and `total_return_pct` are both fractions `(peak-eq)/peak` and `(final-initial)/initial`. Same unit. Not filed.
- The packet paste shows `pip_size=0.0001`. The current file at line 62 reads `_BTT["default_pip_size"]`. Not filed.

```python
def test_zero_trade_run_does_not_adopt_an_older_ledger(tmp_path, monkeypatch):
    old = tmp_path / "earlier" / "XAUUSD_trades.csv"
    old.parent.mkdir()
    old.write_text("pnl_rr_net\n2.5\n", encoding="utf-8")

    class _Cfg:
        @staticmethod
        def from_prod_config(**kwargs):
            return object()

    class _Loader:
        def __init__(self, *args, **kwargs):
            pass
        def count(self):
            return 1
        def stream(self):
            return iter(())

    class _Metrics:
        capital_curve = {"initial_capital": 100.0, "final_capital": 100.0}
        total_candles = 1
        max_drawdown_pct = 0.0

    class _Runner:
        def __init__(self, *args, **kwargs):
            pass
        def run(self, *args, **kwargs):
            return _Metrics()

    import runtime.backtest_v2 as bt
    monkeypatch.setattr(bt, "BacktestConfig", _Cfg)
    monkeypatch.setattr(bt, "BacktestRunner", _Runner)
    monkeypatch.setattr(bt, "CandleLoader", _Loader)
    from runtime.exit_model_band import _run_one
    out = _run_one("x.csv", "XAUUSD", "1", str(tmp_path))
    assert out["trade_count"] == 0
```

This fails on current code: `_run_one` reads `earlier/XAUUSD_trades.csv` and returns `trade_count == 1`.

## PACKET A-0283

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/layer_trace.py:128-137` | Any `RuntimeError` or `KeyError` from `get_prod_section` returns an enabled config built from `DEFAULT_*`. `get_prod_section` raises `RuntimeError` both when the section is absent (`production_config.py:520-524`) and when the registry file is missing (`:120-125`, "never run with engine defaults"). | Default on only for an absent `layer_trace` section, as this method's docstring says. A missing registry or a bad version must propagate. | `LayerTraceConfig.from_prod_config(version="no_such_version")`. The registry load raises `RuntimeError`. The method returns `enabled=True` with `results/layer_trace` and `flush_every=200`. | Med | 94 | Catch only the missing-section `RuntimeError`. Re-raise a missing-file or bad-version error. |
| 2 | `src/runtime/layer_trace.py:230-231` and `:299-302` | `rows_written` returns `_rows`, and `_rows` increments when the record is appended to the memory buffer. `flush` has not yet run unless `len(buffer) >= flush_every`. | `rows_written` should be the number of records flushed to the file, or the name should mean "rows accepted". | `flush_every=200`, one `emit`, no `close`. `rows_written` is `1`. The jsonl file does not exist yet. | Low | 90 | Count lines in `flush`, or rename the property to rows accepted. |

Need to see:
- Resolved by read: `get_prod_section` (`production_config.py:490-526`) and `_write` / `close` (`layer_trace.py:299-322`). `json.JSONDecodeError` is not caught. A present section with `enabled` missing still raises `KeyError` from `_require`, outside the `try`. Not filed.
- `emit` raises on an unknown layer or status. That is fail-fast. Not filed.
- `cls` in the unresolved list is the dataclass constructor. Not filed.

High issues: none.

## PACKET A-0284

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_engine_hook.py:662` via `_derive_session` / `_normalize_session:305-310` | The canonical `session` slot is filled by `_derive_session`. The live feeder's `build_features` stores every canonical value as `float` (`feature_pipeline.py:407`), so a London bar arrives as `1.0`. `_normalize_session` looks up `str(1.0)`, which is `"1.0"`, and that key is not in the map. It raises `ValueError`. Integer `1` is rewritten to the label `"london"`. FM-052's registered value is the int8 window code. | Keep the numeric FM-052 code in the canonical slot. `decode_session_ordinal` already accepts an integral float. A text label is a different vocabulary. | `trade_data["session"] = 1.0` with the other required keys present. `_build_ohlcv_and_auxiliary` raises `Unrecognised session value 1.0` and no frame is built. | High | 96 | If `session` is an integral float or int, store `int(session)` in the canonical slot. Do not route it through the label map. |
| 2 | `src/runtime/live_engine_hook.py:671-673` | `double_sweep` is hardcoded to `0.0`. The comment says `FeatureStore._compute_derived` overwrites it. That function overwrites only a missing or `None` value (`feature_store.py:189-195`). A present `0.0` is kept. On the success path `causal_structure_at_bar` or `LiveSweepState.step` replaces it first. If that call throws, the `except` leaves feeder values (`feature_store.py:175-176`) and the history fallback never runs. | The placeholder must be `None`, or it must not be passed, so a causal failure still derives `double_sweep` from `_liquidity_sweep_history`. | Causal structure raises after the history ring holds both a `+1` and a `-1` sweep. The canonical `double_sweep` stays `0.0`. The history rule would have set `1`. | Med | 84 | Set the placeholder to `None`, or omit the key. Let `_compute_derived` fill it only when causal structure did not. |

Need to see:
- Resolved by read: `_normalize_session` (`live_engine_hook.py:269-312`), `build_features` (`feature_pipeline.py:406-407`), `LiveRailFeeder` copying `macd_hist_z` into `macd_hist` (`live_rail_feeder.py:221`). The `macd_hist` to `macd_hist_z` map matches that alias. `macd_hist_raw = macd_line - macd_signal` matches FM-049 at `feature_pipeline.py:678`. Not filed.
- `body_ratio` is `candle_math.body_ratio` (body/range). F-046 is not re-reported. `atr` is passed through as the close-relative slot. F-051, F-072, F-085, and F-112 are not re-reported.
- `LiveSweepState.step` (`level_lifecycle.py:106-128`) returns FM-090..093 and overwrites the placeholder when e01 mode is on and the call succeeds. The unresolved constructor matches `k` and `window`. Not filed.
- `SCHEMA_V8_FEATURE_DIM` is `71` and `CANONICAL_FEATURE_DIM` is `79`. The tail slice is the eight v9 keys. A full key-set diff against `CANONICAL_FEATURES` was not executed in this turn.

```python
def test_pipeline_float_session_ordinal_is_accepted():
    from runtime.live_engine_hook import _normalize_session
    assert _normalize_session(1.0) in ("london", 1, 1.0)
```

This fails on current code: `_normalize_session(1.0)` raises `ValueError` because the lookup key is `"1.0"`.

## PACKET A-0285

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_engine_hook.py:944-949` | When `_may_submit` is true, the MT5 action is `trade_plan["trade_intent"]`, defaulting to `"BUY"` if the key is missing. The planner's intent labels are `LIQ_SWEEP`, `PULLBACK`, `BREAKOUT`, `REVERSAL`, `CONTINUATION`, and `UNKNOWN` (`execution_planner.py:375-383`). `MT5Bridge.send_order` treats every action other than `"BUY"` as a sell (`mt5_bridge.py:198`). `direction` is on the plan and is not read here. | Map `direction` `1` to `BUY` and `-1` to `SELL`. Refuse the send when `direction` is missing. The intent label is not an order side. | `hook_submit_orders=True`, Ultron `decision="approve"`, `final_position_size=0.1`, `direction=1`, `trade_intent="CONTINUATION"`, stops present. The order is sent with action `CONTINUATION`, and the bridge places a sell. | High | 95 | Send `BUY`/`SELL` from `direction`. Do not default the side. |
| 2 | `src/runtime/live_engine_hook.py:945-946` | A missing `stop_loss` / `sl_price` becomes `0.0`. A missing `take_profit_1` / `tp_price` becomes `0.0`. The same function refuses to invent `final_position_size` (`:935-941`). | Refuse the send when either price is absent, the same way a missing lot is refused. A stop at `0` is not "no stop". | An approved result whose plan has `final_position_size` and no stop keys. `send_order` is called with `sl_price=0.0` and `tp_price=0.0`. The only `process` caller fills these keys before approve; this method does not check. | Med | 86 | If either price is missing, log and return `None` before `send_order`. |
| 3 | `src/runtime/live_engine_hook.py:809-811` and `:1429-1432` | `KillSwitch.from_prod_config` failing is logged and ignored. `_get_kill_switch` stays `None`. The caller leaves `_ks_blocked` false when the switch is `None`, then `_may_submit` allows the send. `register_trade_outcome` also returns false when the switch is `None` (`:844-845`), so later losses do not trip it. | A kill-switch init failure should block submission, or the result should say the switch is unavailable. `None` is not "not tripped". | `KillSwitch.from_prod_config` raises. The warning is logged. An approved plan with `hook_submit_orders=True` is still sent. | Low | 84 | On init failure set a sticky tripped flag, and treat `None` as blocked in `_may_submit`. |

Need to see:
- Resolved by read: `_decision_is_approve` (`live_engine_hook.py:93-95`) accepts only `decision` equal to `approve` in any case. Missing decision does not submit. `send_order` (`mt5_bridge.py:169-198`) maps a non-`BUY` action to sell. The planner execute dict carries `direction` and `trade_intent` (`execution_planner.py:319-336`). `process` writes `stop_loss` and `take_profit_1` before `evaluate` (`live_engine_hook.py:1257-1258`) and rejects a falsy stop (`:1327-1340`). That is why finding 2 is Med. Finding 1 still fires on that path because the intent string is never `BUY`.
- Ultron's percent and spread/slippage math is not in these functions. F-082, F-111, and F-073 are not re-reported. `_load_ks_state`'s stub says it fails open; that path is not in the reviewed body.
- `?.from_prod_config` for the kill switch and the telegram bridge is the call inside the swallowed `except`. The swallow is finding 3.

```python
def test_submit_maps_long_direction_not_intent_label(monkeypatch):
    sent = {}

    class _Bridge:
        def send_order(self, **kwargs):
            sent.update(kwargs)
            return 1

    monkeypatch.setattr("runtime.live_engine_hook._get_mt5", lambda: _Bridge())
    monkeypatch.setattr("runtime.live_engine_hook._get_telegram", lambda: None)
    from runtime.live_engine_hook import HookedLiveEngine
    eng = HookedLiveEngine.__new__(HookedLiveEngine)
    eng._hook_submit_orders = True
    eng._emit_live_io(
        ultron_result={"decision": "approve", "final_position_size": 0.1},
        ks_blocked=False,
        trade_plan={
            "trade_intent": "CONTINUATION",
            "direction": 1,
            "stop_loss": 2300.0,
            "take_profit_1": 2320.0,
        },
        pair="XAUUSD",
        timeframe="M15",
        close=2310.0,
        confidence=0.8,
        orch_result=None,
    )
    assert sent["action"] == "BUY"
```

This fails on current code: `send_order` is called with `action="CONTINUATION"`.

STATUS: DONE
checked: 2026-10-24
