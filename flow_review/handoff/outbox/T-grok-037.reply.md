I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The batch has six packets. I'll read the functions under review and the callers those packets depend on.Execution of these paths was not run. Findings below are from source reads. Anything that needs a process run is marked UNVERIFIED.

## PACKET C-0177

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/scanner/universe.py:52-55` | A known asset class whose list is empty takes the same branch as a missing class and logs `unknown asset_class`. `scan` then reports 0 signals. | Log unknown only when the key is absent. An empty known class returns `[]` with no unknown warning. | `Universe({"crypto": []}).symbols("crypto")` after every crypto name was removed. | Low | 95 | Warn only on `asset_class not in self._map`. |
| 2 | `src/scanner/universe.py:52-53` and `:59-61` | A string value is iterated as characters. `scan` then calls the engine once per character. | A non-list value fails at construction. `symbols()` returns symbol strings. | `Universe({"crypto": "BTCUSDT"}).symbols("crypto")` → `["B","T","C","U","S","D","T"]`. | Med | 92 | Copy each value into a `list` of `str` in `__init__` and reject a bare `str`. |
| 3 | `src/scanner/universe.py:59-62`, `src/scanner/scanner.py:66-81` | With `asset_class=None`, names are concatenated with no dedupe. `scan` runs the engine once per entry and can append two BUY signals for one symbol. | One symbol is scanned once per pass. | Map `{"crypto": ["BTCUSDT"], "custom": ["BTCUSDT"]}`, engine returns `{"action": "BUY", ...}`. `scan()` returns two BTCUSDT signals. | Med | 90 | Dedupe in `symbols()` while preserving order, or dedupe inside `scan` before the engine call. |

Need to see:
- Resolved. `_fetch_data` (`src/scanner/scanner.py:99-103`) returns the symbol string when `data_fetcher` is None. Its docstring states that. `tests/test_scanner_ranker.py::test_scanner_error_on_symbol_doesnt_crash` and `test_scanner_returns_buy_signals_only` encode per-symbol `except Exception` and the BUY-only filter. Those are not findings.
- Default map has no cross-class duplicates. Finding 3 is about an override map. Not executed.

No High issue.

## PACKET C-0178

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/scanner/signal_pool.py:54` and `:59`; dedup branch `:71-72` | `k = min(k, _MAX_K)` leaves a negative `k` unchanged. With no correlation engine, `signals[:k]` is a Python end-slice and can return more than `_MAX_K` (the module header says the ceiling is never exceeded). With a correlation engine, `len(selected) >= k` is true immediately, so the same `k` returns `[]`. | `k` is clamped to `0 .. _MAX_K` before either branch. A negative `k` yields an empty list from both branches. | 10 signals, `SignalPool().top_k(signals, k=-1)` returns 9. The same call with a correlation engine returns 0. | High | 96 | `k = max(0, min(int(k), _MAX_K))` before the branch. |
| 2 | `src/scanner/signal_pool.py:73-77` with `src/portfolio/correlation_engine.py:111-112` | A missing `symbol` becomes `""`. `correlation()` returns `0.0` when either name is empty, so `max_corr > threshold` is false and every blank-symbol signal is kept up to `k`. | A signal with no symbol is skipped (the execution loop already rejects a missing symbol later, one signal at a time). Dedup has a real identity before the correlation call. | Two dicts `{}` and `{}`, `k=2`, any `CorrelationEngine`. Both are selected. | Low | 90 | Skip when `symbol` is missing. Do not substitute `""`. |

Need to see:
- Resolved. `ExecutionLoop._process_tick` (`src/execution/loop.py:138-142`) ranks, then calls `top_k(ranked, k=self.top_k)` with default `top_k=3` (`loop.py:73`). The negative-`k` path is the `top_k` argument, not that default. `OpportunityRanker.rank` sorts best-first and writes `_score`. `top_k` trusts that order and never reads `_score`, which matches its docstring.
- `max_correlation_with_existing([], ...)` returns `0.0` (`correlation_engine.py:146-147`), so the first symbol is always eligible at the default threshold `0.7`. Same-symbol pairs return `1.0` (`correlation_engine.py:113-114`), so a repeated real symbol is skipped. Not executed.

```python
def test_negative_k_cannot_exceed_hard_cap():
    pool = SignalPool()
    signals = [{"symbol": str(i), "_score": 1.0} for i in range(10)]
    assert len(pool.top_k(signals, k=-1)) <= 3
```

That assertion fails on current code (`len` is 9). UNVERIFIED by run.

## PACKET C-0179

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/scanner/spine_adapter.py:97-106` | The execute return sets `confidence` to `final_score`, then `**result` overwrites it. `DecisionResult.to_dict` (`src/core/decision_engine.py:61-68`) puts `confidence` = clamped `p_win`. `EngineRunner.run` returns that dict (`src/core/engine_runner.py:1087-1090` and `:1195`) after `p_win` was taken from `ema_momentum_kernel.score` (`:1044-1046`). The scanner therefore receives the kernel score under `confidence`. | `confidence` stays the fusion `final_score` the adapter assigns, which is the field `OpportunityRanker` documents as fusion confidence (`src/scanner/ranker.py:29`). | `run()` returns `{"decision":"execute","final_score":0.91,"confidence":0.42,"selected_direction":1}`. `evaluate` returns `confidence == 0.42`. | High | 93 | Build the mapped keys after `**result`, or pop `confidence` from the runner dict before the merge. |
| 2 | `src/scanner/spine_adapter.py:95-105` | `rr` is `float(result.get("engine_scores", {}).get("rr", 0.0))`. The dict `run()` actually returns has no `engine_scores` key (`engine_runner.py:1084-1093`, `_reject` at `:593-600`, belief HOLD at `:970-976`). `rr` is therefore `0.0`. `zone` is never set. `OpportunityRanker.score_signal` (`ranker.py:62-72`) treats missing `zone` as `0` and `rr` as a reward:risk ratio divided by `3`. Default weights `0.5/0.3/0.2` and `min_score` `0.60` (`ranker.py:16-19`) then give a maximum of `0.5`, so `ExecutionLoop` (`loop.py:138-142`) drops every adapted execute signal. | `rr` is an economic reward:risk ratio when one exists, and it is absent when the runner did not produce one. `zone` is the zone quality the ranker scores, or the signal fails closed instead of scoring as zeros. | Execute return with `final_score=0.91`, `confidence=0.9`, `selected_direction=1`, no `engine_scores`. Adapter `rr` is `0.0`, no `zone`. `OpportunityRanker().rank([signal])` is `[]`. | High | 88 (source-traced; ranker arithmetic UNVERIFIED by run) | Stop defaulting a missing `engine_scores.rr` to `0.0`. Pass a real `rr_ratio` / zone score from the runner output, and fail closed when they are absent. |
| 3 | `src/scanner/spine_adapter.py:82-94` | Missing `selected_direction` defaults to `0`, and `direction >= 0` maps that to `BUY`. `EngineRunnerOutput` (`src/core/types.py:60`) defines `0` as none, `1` as BUY, `-1` as SELL. `RegimeGovernor.evaluate` applies `DIRECTION_PENALTY` when direction is `0` and can still return `allow=True` (`src/core/regime_governor.py:254-303`). `DecisionEngine.evaluate` does not read direction. The legacy governor does reject direction `0` (`engine_runner.py:344-346`); the enabled governor does not. | Direction `0` or a missing direction returns `NO_SIGNAL`. `BUY` is only direction `> 0`. `SELL` is direction `< 0`. | `{"decision":"execute","final_score":0.8,"selected_direction":0}` → `action == "BUY"`. `MultiSymbolScanner` default `filter_action` is `"BUY"`, so the signal is kept. Reachability through a live `RegimeGovernor` pass is source-traced and UNVERIFIED by run. | High | 90 on the mapping; 70 on the live governor pass | `if direction > 0: BUY elif direction < 0: SELL else: NO_SIGNAL`. |

| 4 | `src/scanner/spine_adapter.py:84-92` | On the non-execute branch, `final_score` is a local used as `confidence` and is not written as a key. `_reject` and the belief `HOLD` return have no `final_score` key, so the docstring's minimum key is absent. `**result` also restores `decision` to the runner's original text (`"REJECT"` / `"HOLD"`). | Every return includes `final_score`. `decision` stays the lowered token the branch just computed. | `run()` returns `{"decision":"HOLD","reason":"belief"}`. Result has `action=NO_SIGNAL`, `decision="HOLD"`, and no `final_score`. | Low | 92 | Set `final_score` on that dict and merge mapped keys after `**result`. |
| 5 | `src/scanner/spine_adapter.py:46-70` | `session` (default `"london"`) is stored only on `context`. `TrapValidatorEngine` reads `input_data["session"]` (`src/engines/trap_validator_engine.py:68`). `EngineRunner.run` has no read of `context["session"]`. | The session that reaches the session gate is the bar's session on the feature dict. A constructor override that does not bind is not presented as the decision session. | `SpineAdapter(runner, session="new_york").evaluate("XAUUSD", {"session": "asia", ...})`. The gate sees `asia`. `context["session"]` is `new_york` and nothing in `run()` reads it. | Low | 85 | Drop the unused context copy, or document that `data["session"]` is the only session the spine gates on. |
| 6 | `src/scanner/spine_adapter.py:70` | `data.get("candle_idx", 0)` runs outside the `try`. A non-dict `data` raises `AttributeError` instead of the documented `NO_SIGNAL` dict. `MultiSymbolScanner._fetch_data` returns a bare symbol string when `data_fetcher` is None. | Non-dict `data` returns the same `NO_SIGNAL` / `reason` shape as a runner exception. | `evaluate("EURUSD", "EURUSD")` raises `AttributeError`. The scanner's own `except` then skips the symbol. | Low | 95 | Move the `data.get` inside the `try`, or reject a non-dict before `run()`. |

Need to see:
- Resolved by read. `engine_scores` is not attached on the success return, the `_reject` return, or the belief `HOLD` return. `types.py` lists `engine_scores` as an optional `EngineRunnerOutput` field; the implementation does not fill it. UNVERIFIED by running `EngineRunner.run`.
- No pytest covers `SpineAdapter`.

```python
def test_mapped_confidence_survives_runner_confidence_key():
    class Runner:
        def run(self, input_data, context, actual_pnl=None):
            return {"decision": "execute", "final_score": 0.91,
                    "confidence": 0.42, "selected_direction": 1}
    out = SpineAdapter(Runner()).evaluate("EURUSD", {"candle_idx": 1, "session": "london"})
    assert out["confidence"] == 0.91

def test_missing_engine_scores_does_not_emit_rr_zero():
    class Runner:
        def run(self, input_data, context, actual_pnl=None):
            return {"decision": "execute", "final_score": 0.91,
                    "confidence": 0.91, "selected_direction": 1}
    out = SpineAdapter(Runner()).evaluate("EURUSD", {"candle_idx": 1, "session": "london"})
    assert out.get("rr") not in (0, 0.0)

def test_direction_zero_is_not_buy():
    class Runner:
        def run(self, input_data, context, actual_pnl=None):
            return {"decision": "execute", "final_score": 0.8, "selected_direction": 0}
    out = SpineAdapter(Runner()).evaluate("EURUSD", {"candle_idx": 1, "session": "london"})
    assert out["action"] == "NO_SIGNAL"
```

All three fail on current code. UNVERIFIED by run.

## PACKET C-0180

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/scanner/universe.py:39` | An override map is stored by reference. The default map is deep-copied. `add_symbol` / `remove_symbol` then mutate the caller's dict. | The universe owns its map. Later edits leave the caller's object unchanged. | `shared = {"crypto": ["BTCUSDT"]}`; `Universe(shared).add_symbol("ETHUSDT", "crypto")`; `shared["crypto"]` is `["BTCUSDT", "ETHUSDT"]`. | Med | 96 | `self._map = copy.deepcopy(symbol_map)` and coerce each value to a fresh `list`. |
| 2 | `src/scanner/universe.py:76-83` | `remove_symbol` deletes the first list membership and returns `True`. The same name in a later class remains, so `symbols()` still yields it. | `True` means the name is absent from every class. | `Universe({"crypto": ["BTCUSDT"], "fx": ["BTCUSDT"]}).remove_symbol("BTCUSDT")` returns `True` and `symbols()` still contains `BTCUSDT`. | Med | 93 | Remove the name from every class, then return whether any removal happened. |

Need to see: none. `asset_classes` (`universe.py:64-66`) returns `list(self._map.keys())`. No further callee. Not executed.

No High issue.

## PACKET C-0078

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/charts/chart_series.py:269` and `:314` | The no-layer guard and `V1_crt_state_color` treat only the exact source `"NONE"` as absent. Source `"UNAVAILABLE:<reason>"` (the third form named on `ChartSeries.crt_state_source`, line 75) still sets the colour layer on. If `base_transitions` is positive, `crt_aliasing` evaluates the `UNAVAILABLE` sentinel as a CRT dwell and can emit the Legible note. | An `UNAVAILABLE:` source takes the same path as `"NONE"`: `change_rate` is null, `aliased` is false, and `V1_crt_state_color` is false. | `ChartSeries("XAUUSD","H1", bars, ["UNAVAILABLE"]*10, "UNAVAILABLE:spine down", {}, base_bars=40, base_transitions=2)`. `build_legend` sets `V1_crt_state_color` true. `crt_aliasing` sets `aliased` false and a Legible note (`per_bucket` 4, `dwell` 20). The production `unavailable()` track uses `transitions=0`, so `chart_api` hits the UNDETERMINED branch instead. This example is the function's own inputs. UNVERIFIED by run. | Med | 78 | Treat `crt_state_source == "NONE" or crt_state_source.startswith("UNAVAILABLE")` as no CRT layer in both places. |
| 2 | `src/charts/chart_series.py:327-331` | `clock_note` always states that timestamps are canonical UTC and that `clock_id` was normalized once. `timestamp_clock` is copied from the pin beside that sentence, with no check that the pin agrees. | The note matches `config_pin["timestamp_clock"]`. A pin that is not UTC does not get a UTC sentence. | `config_pin={"timestamp_clock": "broker_local", "clock_id": "x"}`. Legend JSON carries `timestamp_clock=broker_local` and a note that says canonical UTC. | Low | 88 | Build `clock_note` from `timestamp_clock` / `clock_id`, and use the UTC sentence only when the pin says UTC. |

Need to see:
- Resolved. `sha256_file` (`chart_series.py:171-176`) is `hashlib.sha256` over the file bytes. `write_export` does not call it. The pack docstring lists `series.csv`, `legend.json`, `config_pin.json`, and `INDEX.md`. No hash file is required there.
- `to_timeframe` (`chart_series.py:115-125`) delegates M15/H1/H4/D1 to `resample` and W1/MN1 to `aggregate_calendar`, matching the authority card. Those functions are outside this packet.
- `chart_api.py:347-361` scopes `base_bars` / `base_transitions` to the rendered window. `tests/test_chart_series.py::test_aliasing_uses_window_matched_base_count` pins that contract. The ratio in `crt_aliasing` matches that contract when the caller passes window counts.
- `tests/test_chart_series.py:229` pins `CRT_UNAVAILABLE not in CRT_COLOR_TOKENS`. Omission of a colour for that sentinel is intentional. `render.py:134-135` skips `CRT_UNAVAILABLE` spans. Not re-reported as a missing colour.
- Parent-timeframe states `RANGE_C1` / `MANIPULATION_C2` / `DISTRIBUTION_C3` are a disjoint subgraph (`src/config_layer/state_identity.py:103-111`) and are not execution-track colours. Not a finding in this packet.

No High issue.

## PACKET C-0080

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/charts/crt_overlay.py:172-182` | A timestamp missing from `base_ts` is omitted. `agreement` is `modal_count / matched_count`. The return has no unmatched count. A partial join can report agreement `1.0`. Sibling `_bar_positions` (`crt_overlay.py:151-155`) raises if any timestamp is absent. This diagnostic does not gate the render (`track_from_events` still stores `offset=modal_shift`). | `agreement` is over the events the caller passed, and the return includes how many timestamps did not join. | `base_ts = [t0, t1]`, events `[(0, "RANGE", t0), (5, "SWEEP", t_missing)]`. Result is `modal_shift=0`, `agreement=1.0`, `distinct_shifts=1`. | Low | 86 | Count misses. Set `agreement` to `modal / len(events)` or return `unmatched` next to `agreement`. |
| 2 | `src/charts/crt_overlay.py:178` | `max(shifts, key=...)` keeps the first inserted shift when two shifts share the highest count. That value is what `CRTTrack.offset` stores (`crt_overlay.py:296`). | A tie is visible (`agreement == 0.5` and `distinct_shifts > 1` already helps) and the chosen modal is defined. | Two events, shifts `0` and `62`, one each. `modal_shift` is whichever shift appeared first. | Low | 70 | On a tie, record every modal key, or pick the shift by a written rule. |

`CRTTrack.resolved` (`crt_overlay.py:67-68`) is `source.startswith("RESOLVED")`. `unavailable()` sets `UNAVAILABLE:<reason>`, so `resolved` is false. `tests/test_chart_series.py::test_unavailable_track_never_emits_a_real_state` pins that. No finding on `resolved`.

Need to see:
- The packet paste of `index_shift_diagnostic` uses raw timestamps (`pos = {ts: i ...}`). The file at `crt_overlay.py:169-173` normalizes both sides with `UTC_CALENDAR.wall` (`from_utc_scalar` strips an aware UTC tz). This review used the file. Aware-vs-naive mismatch is handled there. UNVERIFIED by run.
- F-089 was not re-reported.

No High issue.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
