I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet is six reviews. I'll read the functions and the callers the packets leave unresolved, then write the reply from the code only.## PACKET A-0299

no findings

Need to see: none. `ParentCandleBuilder` is constructed with `keep=3` (`parent_crt_feed.py:72`). On each close, `push` classifies `_prev_parent` against the parent just appended, and `last_range_ratio` reads `parent_history[-2]` and `[-1]`, the same pair. The zero-range fallback `1.0` matches `classify_htf_state` at `htf_state.py:96`.

## PACKET A-0300

no findings

Need to see: none. `ParentCandleBuilder.push` returns true only after the closed parent is appended. `swept_high` / `swept_low` / `directional_impulse` match the calls in `_detect_parent_sweep` and `_directional_impulse_confirmed`. Both-sides priority (high sweep wins, direction SHORT) is the same rule as `RangeDetector.detect_sweep`. `resolve_objective` matches GP-03 (`close >=` / `close <=` is ACHIEVED) and GP-02 (strict beyond is INVALIDATED).

Not re-reported: `MKT-C05` already records `htf_state.py:105-108` (`expansion_min_range_ratio` decides nothing, disposition DEPRECATED), the doji-as-bearish colour test, and the inside-gap fallthrough to ACCUMULATION. `F-075`, `F-078`, and `F-089` are in the packet KNOWN list.

## PACKET A-0301

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/parent_crt_feed.py:49-54` called from `:175-182` and `:188` | `_require` always reports `parent_crt.<key>`. Nested reads use that same helper, so a missing `htf_state.expansion_min_range_ratio` or `objective_gate.enabled` is reported as a top-level `parent_crt` key. The raise itself is real. | The error names the section that was actually read: `parent_crt.htf_state.expansion_min_range_ratio` or `parent_crt.objective_gate.enabled`. | Config has `parent_crt.enabled` and `parent_crt.htf_state` with no `expansion_min_range_ratio`. `KeyError` text is `parent_crt.expansion_min_range_ratio is required`. Adding that key on the top-level `parent_crt` object leaves the nested read still failing. | Low | 95 | Pass the dotted section into `_require`, or raise from the nested dict with the full path. |

Need to see: none. `HTFStateThresholds.__post_init__` already rejects non-positive ratios and `accumulation_max_range_ratio > distribution_min_range_ratio`. `objective_gate.enabled` is required here and consumed by `CRTEngine` (`crt_engine_v2.py:3188`), which is the `F-078` gate, so the discarded return in `from_prod_config` is a presence check.

## PACKET A-0302

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/unified_replay_harness.py:258` and `:120-131` and `:225` and `:243` | Default `--config` is `configs/production/v1_multi_2026_03.json`. Layer A loads `PROD_VERSION` from `configs/production/ACTIVE_VERSION`, which reads `v2_htfcrt_2026_08`, then `ConfigBuilder.from_existing(..., extra_overrides=params)` overwrites that CRT with the file's `params`. Layer B passes the whole file dict into `run_backtest`. The report's `config_version` is `config.get("version")` from the file. | One config drives both layers, and `config_version` is the version whose CRT and `engine_runner` actually ran. The default file is the active version. | Default CLI, no `--config`. v1 `params`: `retest_depth_max` 0.3, `retest_atr_depth_fraction` 0.5, `atr_multiplier_min` 1.5, `expansion_atr_min_distance` 0.2, and `engine_runner.rr_fusion.enabled` true. Active `v2_htfcrt_2026_08` params are 0.15, 0.3, 1.0, 0.3, and `rr_fusion.enabled` false. All five param names are `CRTConfig` fields (`state_identity.py:147-160`), so the overlay applies. v2 truth runs active CRT with v1 thresholds. BitNet runs the v1 `engine_runner`. The report says `v1_multi_2026_03`. | High | 92 | Resolve one config (explicit `--config`, otherwise the active version) and pass that object to both layers. Stop overlaying a second file's `params` onto `PROD_VERSION`. Write `config_version` from the CRT that was built. |
| 2 | `src/runtime/unified_replay_harness.py:230-234` and `src/runtime/backtest_bitnet.py:206` | Any `FileNotFoundError` from `run_backtest` is re-raised as "Unified replay requires a BitNet model". `run_backtest` opens `logs/backtest_decisions_...jsonl` before it loads the model, and it does not create `logs/`. | A missing log directory, a missing CSV, and a missing model each keep their own error. Only the model-file failure from `BitNetRunner` uses the train-BitNet message. | `logs/` absent. `open` at `backtest_bitnet.py:206` raises `FileNotFoundError`. The harness tells the operator to run `train_bitnet.py`. | Med | 90 | Create `logs/` before the open, or catch `FileNotFoundError` only around `BitNetRunner(...)`. |
| 3 | `src/runtime/backtest_bitnet.py:365-407` and `:426-427` | `accept_count` increments before `runner.run`. If that call raises, the `except` also increments `reject_count` and appends an ERROR row. If the engine row was already appended, the `except` appends a second row. Printed `total = accept_count + reject_count` then exceeds `len(results)`. | One row increments one counter. A failed `runner.run` is an error only. The printed rate uses that single accounting. | One row, `gate_mode="score_only_audit"`, `runner.run` raises. `accept_count` is 1, `reject_count` is 1, printed total is 2, `len(results)` is 1, printed accept rate is 50%. The JSON summary from `_summarize_bitnet_results` counts the ERROR row on its own; the stdout rate is the one that is wrong. | Med | 95 | Increment `accept_count` only after `runner.run` returns. On exception, append one ERROR row and do not also count an accept. |
| 4 | `src/runtime/unified_replay_harness.py:76-86` | Timestamp parsing uses `errors="coerce"`. The function raises only when every value is NA. The window is `ts >= cutoff`, and there is no branch that reports rows which failed to parse. | A partial parse failure fails the run, or the dropped rows are counted in the parent sidecar. | A frame whose `timestamp` column has one unparseable cell and the rest valid. `ts.isna().all()` is false, so the function continues. Whether that cell fails `ts >= cutoff` and is dropped is pandas NA comparison behaviour. **UNVERIFIED** (not executed this session). | Med | 80 | After `to_datetime`, if `ts.isna().any()`, raise with the bad-row count. |
| 5 | `src/runtime/unified_replay_harness.py:214-216` and `src/runtime/backtest_v2.py:1171-1172` | `loader.count()` is `len(corpus.text.splitlines()) - 1`. `BacktestRunner.run` uses that integer as `total_candles`, including the CAGR year count at `backtest_v2.py:1893`. A trailing blank line is a line `stream()` does not yield. | `total_candles` is the number of candles `stream()` yields. | A CSV that ends with a blank line. `splitlines()` keeps the empty string, so `count()` is one above the yielded candles. **UNVERIFIED** for a specific file; the `splitlines` expression and the CAGR use were read. | Low | 85 | Pass `sum(1 for _ in loader.stream())` only if the stream is not consumed, or count yielded rows inside `run`. |

Need to see: none that block the rows above. `AdmittedCorpus.frame` is the canonical-UTC frame (`corpus_store.py:616-626`). `CandleLoader.stream` is a separate iterator from `count()`, so the call order `run(loader.stream(), loader.count())` does not exhaust the stream. `months=None` on the BitNet call is consistent with the CSV already being windowed. `sequence_check=False` on the parent load is the documented identity-only admit; the v2 stream still has the inline order check.

High test (not executed):

```python
def test_default_v1_file_does_not_overwrite_active_crt_params():
    import json
    from pathlib import Path
    from runtime.unified_replay_harness import _build_backtest_v2_config
    v1 = json.loads(Path("configs/production/v1_multi_2026_03.json").read_text(encoding="utf-8"))
    cfg = _build_backtest_v2_config(v1, "XAUUSD")
    assert cfg.crt_config.retest_depth_max == 0.15  # active v2_htfcrt_2026_08
```

On the current source the overlay leaves `retest_depth_max == 0.3`, so this assertion fails. **UNVERIFIED** by running it.

## PACKET A-0076

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/acceptance_controller.py:97` and `:105` and `:113-115` | `min_history`, `acceptance_window`, `theta_min`, and `theta_max` are stored with no relation check. The score deques use `maxlen=acceptance_window`. `compute_thresholds` and `adjust_thresholds` wait until `len(...) >= min_history`. A window shorter than `min_history` never fills. `min_history <= 0` makes `len < min_history` false on an empty deque, so the warm path runs immediately. `theta_min > theta_max` makes `_clamp` return `theta_min` for every value (`max(lo, min(hi, v))`). | Construction raises when `acceptance_window < min_history`, when `min_history < 1`, or when `theta_min > theta_max`. | `acceptance_window=10`, `min_history=30`. After any number of `update_metrics` calls, `len(self._engine_scores)` stays 10, `compute_thresholds` always returns `_cfg_defaults`, and `adjust_thresholds` returns at the history check. Active `v2_htfcrt_2026_08` is `window=200`, `min_history=10`, so this combination is a bad config, not the live file. Empty-array `np.percentile` when `min_history <= 0` was not executed. **UNVERIFIED** numpy result. | Med | 95 for the window stall; 70 for the empty-array raise | In `__init__`, raise `ValueError` for those three relations before building the deques. |

Need to see: none. Active `acceptance_controller.fusion_percentile` is `85`, and `np.percentile(..., 85)` is the 85th percentile the tests lock. `score_threshold` stays on `base_config` (`_SECTION_KEYS` does not include it). Cold-path return of an unclamped `0.45` is the tested contract (`test_returns_defaults_when_cold`).

## PACKET A-0077

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/convergence_controller.py:306-311` and `src/core/engine_runner.py:884`, `:918`, `:940`, `:1008`, `:1027`, `:1115-1124` | `record_outcome` requires one call per bar after `apply()`. `FusionEngine.compute` calls `apply` at `fusion_engine.py:550`. `EngineRunner.run` then returns through `_reject` on missing engines (`:918`), `low_fusion_score` (`:940`), and both regime-gate blocks (`:1008`, `:1027`) before `update_metrics`, `adjust_thresholds`, and `record_outcome` at `:1115-1124`. Those bars are absent from both rolling windows. | Every bar that reached `apply()` appends one outcome, and the acceptance controller records that same bar. | A bar whose fusion `final_score` is below `dual_engine.fusion_min_score`. `apply()` has already read `_outcome_window` and may have stepped `_threshold`. `_reject("low_fusion_score")` returns. `record_outcome` is not called. The next bar's accept rate is computed only from bars that survived fusion, belief, and the regime gate. Live pin of theta was not measured. **UNVERIFIED** as a runtime rate; the return path was read. | High | 90 | Call `update_metrics`, `adjust_thresholds`, and `record_outcome` on those `_reject` paths, with `accepted=False`. |
| 2 | `src/core/acceptance_controller.py:139-145` and `:152-153` and `:173-174` | A bar with an empty `engine_scores`, or with every value `None`, appends fusion and accepted and skips the engine deque. `adjust_thresholds` gates on `len(_accepted_flags)`. `compute_thresholds` gates on `len(_engine_scores)` and, while cold, returns `_cfg_defaults`, which holds the raw score rather than `_theta`. | One bar appends one sample to all three deques, or the bar is refused. The threshold dict returns the theta `adjust_thresholds` just wrote once history is warm. | `min_history=2`. Two calls `update_metrics({}, 0.9, True)` then `adjust_thresholds()`. Accepted length is 2, so theta moves by `alpha * (1.0 - target_mid)`. Engine length is 0, so `compute_thresholds()` still returns the cold `score_threshold`. The production caller at `engine_runner.py:1116-1119` builds the dict from `engine_results` and was not shown to pass `{}` on that line. | Med | 95 | If there is no engine value, append a recorded sentinel or skip the fusion and accepted appends too. Gate both warm paths on the same length. |

Need to see: none. `EngineRunner.run` calls `get_thresholds` before the decision and `update_metrics` then `adjust_thresholds` then `record_outcome` only on the path that reaches `:1115`. Early returns at `:668`, `:755`, and `:859` are before `fusion.compute`, so they have not called `apply()`.

High test (not executed):

```python
def test_fusion_reject_records_the_bar(monkeypatch):
    calls = []
    runner = make_runner_whose_fusion_score_is_below_fusion_min_score()
    monkeypatch.setattr(runner._convergence, "record_outcome", lambda accepted: calls.append(accepted))
    runner.run(one_bar_features, context={})
    assert calls == [False]
```

On the current source `_reject` at `engine_runner.py:940` returns first, so `calls` stays `[]` and the assertion fails. **UNVERIFIED** by running it.

STATUS: DONE
checked: 2026-10-24
