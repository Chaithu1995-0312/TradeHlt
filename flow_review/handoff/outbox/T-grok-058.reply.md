I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file continues past A-0083. I'll read the rest, then the omitted functions the reviews depend on.## PACKET A-0078

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see:
- Protocol bodies for `win_rate`, `avg_rr_net`, and `to_dict` are `...`. Behaviour was read from `BacktestMetrics` at `src/runtime/backtest_v2.py:1627-1688` and the fill at `:1851-1852`: `win_rate = wins / (wins + losses)` with `wins = pnl_rr_net > 0` and `losses = pnl_rr_net <= 0`, so the denominator is every closed trade and a zero-R trade counts as a loss. `avg_rr_net` uses that same denominator. SPEC is UNKNOWN and that partition is internally consistent. Runtime not executed (UNVERIFIED).

## PACKET A-0079

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/core/collector.py:86-97 | Converts `np.floating`, `np.integer`, `ndarray`, `dict`, and `list`/`tuple`, then returns every other object unchanged. `np.bool_`, `np.datetime64`, `set`, and non-string dict keys are left as-is. `json.dumps` then raises, so `collect` never writes the line. | Emit only types `json.dumps` accepts: Python `bool` / `str` / `int` / `float` / `None`, string keys, and nested lists. | `{"flag": np.bool_(True)}` passed through `_json_serializable` into `json.dumps`. | Med | 80 | Handle `np.bool_` and `np.datetime64`, stringify keys, and reject or stringify leftover types. Not executed (UNVERIFIED). |
| 2 | src/core/collector.py:87-88 | `float(np.nan)` stays NaN. `json.dumps` writes the token `NaN`, which is not JSON. | Write `null` for non-finite floats so a strict reader can parse the line. | `np.float64("nan")` inside a feature dict. | Low | 75 | Map NaN and Inf to `None` before dump. Not executed (UNVERIFIED). |

Need to see:
- Whether live engine payloads actually contain `np.bool_` or `datetime64`. Not executed.

## PACKET A-0080

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/core/collector.py:75-83 and :57-68 | With `COLLECTOR_ZONEGATE_SCORE_KEY` unset, the zone key is loaded from `collector.zonegate_score_key`. `ACTIVE_VERSION` is `v2_htfcrt_2026_08` and that JSON has no `collector` section (`get_prod_section` raises `RuntimeError`, re-raised as `ConfigKeyMissingError`). `collect` has no handler, and `HookedLiveEngine.process` calls it at `live_engine_hook.py:1418` before `_emit_live_io`, outside a `try`. `Collector.log` swallows the same error at `:226`. | A missing telemetry key must not abort order emission, and the active config must declare the key the loader requires. | `collect("T1", {}, {"feature_cluster_similarity": {"zone": 0.4}}, {"win": True, "rr": 1.0})` with the env var unset. | High | 85 | Declare `collector.zonegate_score_key` on the active config, and call `collect` after emit or inside a handler that cannot skip the order. Env value not read (UNVERIFIED). |
| 2 | src/core/collector.py:210-212 | `outcome.win` is `decision == "ACCEPT"`. `outcome.rr` is `pnl`. `None` pnl becomes `0.0` in `_to_float` (`:119`). EngineRunner logs `execute` / `reject` / `REJECT` and `pnl=actual_pnl` (`engine_runner.py:1105-1110`), which defaults to `None`. `result` and `rr` on the record are ignored. | `win` should follow a realized result (`WIN` / `LOSS`), and `rr` should be the R multiple, with unknown pnl stored as null. | `{"features": {"id": "T1"}, "decision": "execute", "result": "WIN", "rr": 1.5, "pnl": None, "engines": {}, "fusion": {}}`. | High | 88 | Map `result == "WIN"` to `win`, copy `rr`, and pass `None` through when `pnl` is absent. Not executed (UNVERIFIED). |
| 3 | src/core/collector.py:214 | `context` passed to `collect` is always `{}`. `p_win`, `gaussian_rr`, `rr_fusion`, and `strategy` are therefore the defaults (`0.0` / empty), even when the caller record has them. The live hook calls `collect` directly with a real context; `Collector.log` cannot. | Forward `p_win`, predicted RR, and `strategy` from the record into `context` / `outcome`. | Record with `p_win=0.72` and `strategy.winning_id="S1"` logged via `Collector.log`. The line shows `p_win` 0.0 and `winning_id` `""`. | Med | 90 | Build `context` and the extra outcome keys from the record before calling `collect`. |
| 4 | src/core/collector.py:204 | Trade id is `features.id` only. EngineRunner sets `features` to `input_data` and has no separate trade id (`engine_runner.py:1108`). | Read an explicit trade id, and use `unknown` only when that field is absent. | EngineRunner decision record whose feature dict has no trade id. | Med | 70 | Accept `record["trade_id"]` or `record["id"]` before `features.id`. Whether `input_data` itself contains `id` was not fully traced (UNVERIFIED). |
| 5 | src/core/collector.py:226-230 | `except Exception` logs at info and `json.dumps` the original record with no converter. A non-serializable `raw_record` raises a second exception out of the handler. The success path's record is dropped. | Log the failure at warning with a serializable payload, and still not hide a config error that aborts the live hook. | `Collector().log({"features": None, "engines": {"crt": np.bool_(True)}})` | Med | 80 | Narrow the handler; run the error payload through `_json_serializable`. Not executed (UNVERIFIED). |

Need to see:
- Process environment `COLLECTOR_ZONEGATE_SCORE_KEY`. Not read. If it is set, row 1 does not raise and row 2 is the path that runs.
- Packet paste of `collect` feature defaults (`0.0` / `False`) does not match disk `src/core/collector.py:139-161`, which passes `None` for absent features. That stale default is not a live defect.
- F-038 is already recorded and is not repeated.

```python
def test_collect_requires_declared_zone_key_without_aborting_callers(monkeypatch):
    monkeypatch.delenv("COLLECTOR_ZONEGATE_SCORE_KEY", raising=False)
    from core.collector import collect
    collect(
        "T1",
        {"body_ratio": 0.5},
        {"feature_cluster_similarity": {"zone": 0.4, "score": 0.4}},
        {"win": True, "rr": 1.0},
    )
```

```python
def test_collector_log_preserves_rr_and_realized_win(monkeypatch, caplog):
    import json
    import logging
    monkeypatch.setenv("COLLECTOR_ZONEGATE_SCORE_KEY", "zone")
    from core.collector import Collector
    caplog.set_level(logging.INFO)
    Collector().log({
        "features": {"id": "T1"},
        "decision": "execute",
        "result": "WIN",
        "rr": 1.5,
        "pnl": None,
        "engines": {},
        "fusion": {},
    })
    payloads = [json.loads(r.message) for r in caplog.records if r.message.startswith("{")]
    body = next(p for p in payloads if "outcome" in p)
    assert body["outcome"]["actual"]["win"] is True
    assert body["outcome"]["rr"] == 1.5
```

## PACKET A-0081

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/core/convergence_controller.py:246-249 | After warmup, `penalty = sigmoid(variance)` with `penalty_sig_k=8` and `penalty_sig_t=0.5` (`v2_htfcrt_2026_08.json:660-662`). Four scores in `[0, 1]` have population variance at most `0.25`. At variance `0` the penalty is about `0.018`; at `0.25` it is about `0.119`. `final = base_avg * (1 - penalty)` therefore always haircuts a warm bar and barely moves when the four scores fully disagree. | The penalty center should lie inside the attainable variance range if disagreement is meant to change `final_score`. | Warm controller, `weighted_score=0.80`, scores `{0, 0, 1, 1}` versus `{0.8, 0.8, 0.8, 0.8}`. The two finals differ by roughly a tenth of the score. | Med | 65 | Put `penalty_sig_t` on the variance scale (or penalize stdev / range). Hand-evaluated from the formula, not executed (UNVERIFIED). |

Need to see:
- Packet paste of `apply` / `from_prod_config` omits `zone_dampening_power` and uses a literal `0.5`. Disk `src/core/convergence_controller.py:112` and `:231` read `zone_dampening_power` (active value `4.0`) and `neutral_score()` (active value `0.5` at `v2_htfcrt_2026_08.json:497`). Dampening matches the paste at those numbers.
- `record_outcome` is outside this flow. `engine_runner.py:1114-1124` records DecisionEngine `execute`, while the module docstring pairs the window with `apply()["accepted"]`. Fusion uses `final_score` only (`fusion_engine.py:555`). The threshold bit is unused by the score. SPEC UNKNOWN, so this stays a documentation gap, not a second defect.
- `?.compute` / `cls` are not behavioural gaps. Runtime not executed.

## PACKET A-0082

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/core/decision_engine.py:163-171 and :185-188 | `nan < threshold` and `nan > threshold` are false, so a NaN score, NaN `p_win`, and NaN `weak_component` all pass. `max(0.0, min(1.0, nan))` is `1.0` because `min` is called with `1.0` first. The bar is `execute` at confidence `1.0`. | A non-finite score or probability should reject. | `evaluate(score=0.9, p_win=float("nan"), feature_cluster_similarity={"valid": True}, fusion={"normalized_score": 0.9, "weak_component": 0.0}, config=cfg)` | High | 90 | Reject when any of `effective_score`, `p_win`, or `weak_component` is non-finite, before the comparisons. Not executed (UNVERIFIED). |
| 2 | src/core/decision_engine.py:150 and :178; src/core/engine_runner.py:1065-1082 | `evaluate` uses `fusion["normalized_score"]` when present, else the raw `score`. The production caller passes `fusion_ctx` with only `candle_polarity` and `weak_component = 1 - final_score`. The weak check (`> 0.4`) is then the same score with a floor at `0.6`, and the normalizer output never reaches the gate. | The weak-component check should see a component weakness, and the score check should see the normalized score the comment describes. | `final_score=0.55`, dynamic threshold `0.45`: score gate passes, `weak_component=0.45` rejects as `weak_setup`. | Med | 85 | Pass the fusion result's `normalized_score` and a real weak-component value. |
| 3 | src/core/engine_runner.py:1044-1046; src/core/decision_engine.py:168 | `p_win` compared with `p_win_threshold` (active `0.4`) is `ema_momentum_kernel.score`, not a probability. | `p_win` should be a win probability on the same scale as `p_win_threshold`. | A kernel score of `0.35` rejects as `low_probability` even when the score gate passed. | Med | 85 | Pass a calibrated probability into `p_win`. |
| 4 | src/core/decision_engine.py:218-225 | When every signal is `reject`, the top `fallback_top_n` rows (active `3`) are rewritten to `decision="execute"` with `reject_stage="fallback_top_n"`. Confidence stays `0.0` from `_reject`. The F-048 card says approval is the semantic checks. FIX 4 and `tests/test_crt_fixes.py::test_fallback_fires_when_zero_accepted` encode the rewrite. Callers of `decide_batch` are those tests only. | Either the card should name FIX 4, or a forced execute should not keep confidence `0.0` and a reject stage. | Five signals at score `0.01`, threshold pinned at `0.65`, `fallback_n=2`: two `execute` rows with confidence `0.0`. | Low | 75 | DOCUMENTATION GAP against the F-048 card. Do not delete the tested fallback in this review. |

Need to see:
- Unresolved `?.compute` is `DynamicThreshold.compute`, read at `src/core/dynamic_threshold.py:56-68`.
- F-048 (RR gate removed) and F-013 are not repeated. Runtime not executed.

```python
def test_nan_p_win_does_not_execute():
    from core.decision_engine import DecisionEngine
    cfg = {
        "score_threshold": 0.45,
        "p_win_threshold": 0.4,
        "weak_link_weight": 0.3,
        "weak_component_threshold": 0.4,
        "threshold_percentile": 85,
        "threshold_min": 0.45,
        "threshold_max": 0.65,
        "threshold_window": 1000,
        "fallback_top_n": 3,
    }
    de = DecisionEngine(config=cfg)
    result = de.evaluate(
        score=0.9,
        p_win=float("nan"),
        feature_cluster_similarity={"valid": True},
        fusion={"normalized_score": 0.9, "weak_component": 0.0},
        config=cfg,
    )
    assert result["decision"] == "reject"
```

## PACKET A-0083

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/core/dynamic_threshold.py:66-68 | Index is `floor(n * percentile / 100)`, clamped to `n - 1`. Active percentile is `85` (`v2_htfcrt_2026_08.json:625`). When `n * 85 / 100` is an integer, that is one rank above nearest-rank `ceil(p/100*n) - 1`. A selected NaN is then `min(t_max, nan)`, which keeps `t_max` (`0.65`), so one NaN sample with an empty prior window sets the threshold to the ceiling. | The percentile estimator should be the one the docstring names, and a non-finite sample should not move the threshold. | `n=20`, scores `0..19`, percentile `85` returns `17` (rank 18/20). One update of `float("nan")` then `compute()` returns `t_max`. | Med | 80 | Use a named estimator and drop non-finite scores in `update`. Index and NaN clamp were not executed (UNVERIFIED). |

Need to see:
- SPEC does not name nearest-rank versus linear `p/100*(n-1)`. Empty window returning `(t_min + t_max) / 2` matches the docstring (`0.55` at the active `0.45` / `0.65` bounds). `update` is a one-line append and adds no further defect.

STATUS: DONE
checked: 2026-10-24
