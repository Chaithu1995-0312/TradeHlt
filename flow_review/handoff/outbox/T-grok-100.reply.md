I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is seven semantic reviews. I'll read the cited source around each suspicious branch and judge only what that code does.Reviewed all seven packets in `flow_review/packets/A_batch14.md` against the cited source. No files were edited and no commands were run. Anything that needs an interpreter is marked UNVERIFIED. Packet excerpts that differ from the file were judged from the file.

## PACKET A-0084

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/engine_runner.py:252-277` | `trap_engine` treats only `sweep <= 0` as "no sweep". `_safe_float` returns a real NaN or Inf because `float("nan")` and `float("inf")` succeed (`engine_runner.py:165-169`). The comparison is false for both, so execution reaches `int(sweep)` in the meta dict. | A non-finite `sweep_detected` should take the same closed path as "no sweep" (score 0, direction 0) and return. `run()` calls `trap_engine` with no handler (`engine_runner.py:987`), so the exception leaves the bar. | `sweep_detected=float("nan")` or `float("inf")`, `disp_strength=1`, `trend_bias=1`. `int(nan)` raises `ValueError`; `int(inf)` raises `OverflowError`. UNVERIFIED by execution. | Med | 82 | If `sweep` is non-finite, return the `no_sweep` dict before `int(sweep)`. |
| 2 | `src/core/engine_runner.py:640-646` | `_evaluate_fusion_path` always writes `missing_engines: []` onto the evaluate dict. `FusionEngine.evaluate` (`fusion_engine.py:594-705`) scores gaussian, optional neural, and optional LLM, and `FusionResult.to_dict` has no missing-engine field. | The four-engine completeness rule in the spec should be attested only after those four engines are checked. An empty list here says the set is complete. | `fusion.gaussian is None`: `evaluate` returns a neutral `REJECT`, then the adapter still attaches `missing_engines: []`. `run()` keeps `compute()`'s own list (`engine_runner.py:892-900`), so this bites a caller that merges the evaluate dict. | Med | 80 | Drop the hardcoded list, or set it from the engines `evaluate` actually ran. |
| 3 | `src/core/engine_runner.py:606-627` | The docstring says the vote overrides fusion when `config["use_weighted_vote"]` is true. A repo search finds that name only in this docstring. A missing engine score becomes `neutral_score()`, confidence 0, and the vote still returns a number in `[0, 1]`. `run()` only debug-logs it (`engine_runner.py:908-910`). | The advisory vote should either honor a real config flag or stop claiming one. A missing engine on a completeness-gated path should surface as missing. | `engine_results` with no `"crt"` key. The vote stays near neutral and fusion is unchanged. | Low | 90 | Delete the flag sentence, or read a required key and refuse the vote when an expected engine is absent. |

Need to see:
- `FusionEngine.compute`'s `missing_engines` population (the evaluate adapter does not read it).
- Semantic OS grounding was not run (no shell this session): noun grounding UNVERIFIED.
- `int(nan)` / `int(inf)` / `float("nan")` were not executed.

No High issue, so no failing pytest.

## PACKET A-0085

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/engine_runner.py:302-346` | In a neutral regime, equal scores take `equal_score_trap_default`. The following direction check then rejects the whole bar when that trap direction is 0. `breakout_engine` / `trap_engine` zero direction when `score < min_score` and leave the numeric score in place, so a directionless trap can tie a directed breakout. | A tie should keep a candidate that still has a direction. The bar should reject only when every candidate that cleared `neutral_min_score` has direction 0. | Neutral regime, `neutral_min_score=0.3`, breakout score `0.50` direction `1` (`breakout_min_score=0.4`), trap score `0.50` direction `0` (`trap_min_score=0.6`). Result: `allow False`, reason `regime_neutral_resolved_no_direction`. | Med | 86 | On a score tie, prefer the side whose direction is non-zero; if both are 0, reject. |
| 2 | `src/config_layer/rr/rr_fusion.py:225-231` | Drift trips only when `depth`, `body`, or `disp` is greater than `_DRIFT_THRESHOLD` (`1.5` in `configs/production/v2_htfcrt_2026_08.json`). A large negative value is written into the vector and scored. The zero-filled canonical vector and the gaussian passthrough are the F-038 stub; those are not re-reported. | A magnitude bound should treat a large negative input the same way as a large positive one: passthrough, reason `drift_detected`. | `depth=-10`, `body=0`, `disp=0`, threshold `1.5`. The method calls `predict` on that depth. | Low | 74 | Compare `abs(value)` to the threshold. UNVERIFIED by execution. |

Need to see:
- `NanoInferenceEngine.predict` behaviour on a negative `retest_depth` (the branch is visible; the model output is not).
- `AcceptanceController.compute_thresholds` (`acceptance_controller.py:147-165`) can raise from its arrays. `get_thresholds` (`:182-187`) documents "never raises" and does not catch. That matches the fail-fast spec, so it is not filed as a defect.
- Semantic OS grounding UNVERIFIED (no shell).

No High issue, so no failing pytest.

## PACKET A-0086#1/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/engine_runner.py:707-726` and `:1047-1049` | `zone_result` carries `score`, `direction`, and `meta`. The hard-gate bit stays inside `meta` (and on `_zone_scored["passed"]`, `zone_cluster_score.py:85-88`). `zone_gate_ctx["valid"]` is `zone_result.get("passed", False)`. `DecisionEngine.evaluate` rejects when `valid` is false and `fusion["feature_cluster_similarity_dead"]` is false (`decision_engine.py:157-159`). `fusion_ctx` (`engine_runner.py:1065-1071`) never copies that dead flag. | `valid` should be the hard-gate `passed` bit that `score_zone_cluster` already returns. A pass should reach DecisionEngine as `valid=True`. The dead-engine bypass should see `fusion_result["feature_cluster_similarity_dead"]`. | `score_zone_cluster` returns `passed=True`, `score=0.8`, and `meta={"passed": True, "score": 0.8}`. `zone_gate_ctx["valid"]` is false. Decision reason is `feature_cluster_similarity_invalid`. Active file `configs/production/ACTIVE_VERSION` is `v2_htfcrt_2026_08`, and that config sets `backtest.bypass_zone_invalid` true, so the backtest path drops this reason. A caller that keeps the decision rejects the bar. | High | 95 | Set `zone_result["passed"]` from `_zone_scored["passed"]` and read that key. Copy `feature_cluster_similarity_dead` into `fusion_ctx`. |
| 2 | `src/core/engine_runner.py:885-900` | With `fusion_use_evaluate` true, `final_score` becomes the evaluate-path score (gaussian / neural / LLM). The four engine results stay in `engine_results`. On exception the code logs and keeps `compute()`. Active `v2_htfcrt_2026_08.json` has `fusion_use_evaluate` false. | While the flag is on, the score that passes the fusion gate should be the weighted four-engine score, or the flag should be documented as a different gate with its own completeness check. | Flag true, `compute().final_score=0.2`, evaluate `final_score=0.9`. The gate uses `0.9`. | Low | 85 | Keep `compute()`'s `final_score` as the gate input. Leave evaluate on `evaluate_shadow`. |
| 3 | `src/core/engine_runner.py:990-994` | With the regime governor enabled, a missing or non-`fromisoformat` timestamp becomes `date.today()`. | The quota day should be the candle's own date. A bad timestamp should reject the bar. | `ultron_gate_enabled` true, `timestamp=""`. The quota bucket is the machine's local date, so the same replay on two days lands in two buckets. | Med | 90 | Reject with `bad_timestamp`. Remove `date.today()`. |
| 4 | `src/core/engine_runner.py:956` | Step 1 uses `(context or {})`. The belief lookup calls `context.get` directly, before the `_belief_enabled` check. | A `context` the rest of `run()` accepts should survive this line. | `run(input_data, None)` raises `AttributeError` with belief disabled. | Low | 88 | Use `(context or {}).get(...)`. |

Need to see:
- Whether any live caller of `EngineRunner.run` bypasses `feature_cluster_similarity_invalid`. The backtest bypass is in `backtest_v2.py:4098-4106`. Live-rail reachability was not re-run (F-103 stands; this wiring is separate).
- `ScoreNormalizer.push_and_normalize` (`fusion_engine.py:51-59`) is omitted from `fusion_ctx`, so DecisionEngine's `normalized_score` preference (`decision_engine.py:150`) stays on `final_score`. Same scale as the fusion gate in `run()`. Left as an observation.
- Semantic OS grounding UNVERIFIED. The High pytest below was not executed.

```python
def test_hard_zone_pass_is_valid_at_decision(monkeypatch):
    """FAILS today: meta.passed True still arrives as feature_cluster_similarity.valid False."""
    import core.engine_runner as er
    from core.decision_engine import DecisionEngine

    seen = {}

    def _capture(self, score, p_win, feature_cluster_similarity, fusion, config):
        seen["valid"] = bool(feature_cluster_similarity.get("valid", False))
        return {"decision": "reject", "reason": "probe"}

    monkeypatch.setattr(DecisionEngine, "evaluate", _capture)
    monkeypatch.setattr(
        er,
        "score_zone_cluster",
        lambda *a, **k: {
            "score": 0.8,
            "passed": True,
            "meta": {"score": 0.8, "passed": True},
        },
    )
    runner = er.EngineRunner.__new__(er.EngineRunner)
    runner.config = {
        "debug_mode": False,
        "feature_cluster_similarity_cluster_threshold": 0.5,
        "feature_cluster_similarity_execution_mode": "normal",
        "feature_cluster_similarity_mode": "hard",
        "feature_cluster_similarity": {"cluster_min_n": 1, "cluster_spread_max": 1.0},
    }
    runner.adapter = type("A", (), {"compute": lambda self, d: {"score": 1.0}})()
    runner.gaussian = type("G", (), {"compute": lambda self, d, direction: {"score": 0.6}})()
    runner.rr = type("R", (), {"compute": lambda self, d: {"score": 0.6}})()
    runner.rr_fusion = None
    runner.gaussian_shadow = None
    runner.fusion = type("F", (), {"compute": lambda self, engines, regime: {"final_score": 0.7, "missing_engines": []}})()
    runner.decision = DecisionEngine.__new__(DecisionEngine)
    runner.collector = type("C", (), {"log": lambda self, r: None})()
    runner._zone_gate = type("Z", (), {})()
    runner._audit = type("U", (), {"start_bar": lambda *a, **k: None, "record_zone": lambda *a, **k: None, "record_engines": lambda *a, **k: None, "record_fusion": lambda *a, **k: None, "finalize": lambda *a, **k: None, "flush": lambda *a, **k: None})()
    runner._acceptance = type("Acc", (), {"get_thresholds": lambda self: {}, "update_metrics": lambda *a, **k: None, "adjust_thresholds": lambda self: None})()
    runner._convergence = type("Cv", (), {"record_outcome": lambda self, a: None})()
    runner._fusion_use_evaluate = False
    runner._fusion_compare_evaluate = False
    runner._belief_enabled = False
    runner._regime_governor_enabled = False
    runner._last_regime = None
    runner._score_component_weights = (0.35, 0.25, 0.20, 0.20)
    runner.dual_cfg = {
        "fusion_min_score": 0.0,
        "trend_strength_threshold": 0.1,
        "momentum_threshold": 0.1,
        "range_volatility_threshold": 0.2,
        "regime_trend_confirmation": "none",
        "breakout_min_score": 0.0,
        "trap_min_score": 0.0,
        "neutral_min_score": 0.0,
    }
    runner.run(
        {
            "direction": 1,
            "close": 100.0,
            "trend_bias": 1.0,
            "ema_spread": 0.4,
            "momentum_score": 0.4,
            "volatility_ratio": 1.0,
            "sweep_detected": 0.0,
            "disp_strength": 0.2,
            "instrument": "XAUUSD",
        },
        {},
    )
    assert seen["valid"] is True
```

## PACKET A-0086#2/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/engine_runner.py:1047-1049` (object built at `:721-726`) | `zone_gate_ctx["valid"]` reads `zone_result["passed"]`. That key is absent. `passed` lives on `zone_raw` / `meta`. `fusion_ctx` supplies `candle_polarity` and `weak_component` only, so `feature_cluster_similarity_dead` stays false at `decision_engine.py:157`. Every bar that reaches Step 7 is `feature_cluster_similarity_invalid` while the hard gate's own bit can be true. | `valid` should equal the hard-gate pass bit. The dead-engine flag from `fusion.compute` should travel in `fusion`. | Same as A-0086#1 row 1: `passed=True` inside `meta`, `valid` false at the decision call. Active config `bypass_zone_invalid` true masks this on the backtest path only. | High | 95 | `valid=bool(zone_raw.get("passed", False))`. Copy `feature_cluster_similarity_dead` from `fusion_result`. |
| 2 | `src/core/engine_runner.py:990-994` | Unparseable or empty `timestamp` becomes `date.today()` for the regime-governor quota. | Reject the bar. The quota day should be the candle date. | `timestamp="not-a-date"`, governor enabled. Two replays on different wall-clock days use different quota dates. | Med | 90 | Fail closed on `ValueError` / empty timestamp. |
| 3 | `src/core/engine_runner.py:966-973` | A belief `HOLD` returns before `collector.log`, `_audit.finalize`, and `_audit.flush`. | A belief block should close the audit bar the same way the other reject paths do. | Belief enabled, tracker `approved=False`. The open audit bar from `start_bar` is left unfinished, and the collector has no row. | Low | 85 | Call `_audit.finalize` / `flush` and log the HOLD before returning. |
| 4 | `src/core/engine_runner.py:956` | `context.get` assumes `context` is a dict. Earlier lines coerce `None`. | Use the same coerce. | `context=None` raises `AttributeError` before the belief flag is tested. | Low | 88 | `(context or {}).get`. |

Need to see:
- `RegimeGovernor.evaluate`'s quota behaviour once a real candle date is supplied (the fallback is the defect; the governor body was not required to judge it).
- Semantic OS grounding UNVERIFIED. The pytest was not executed.

The High test is the same as A-0086#1. It fails on current `run()` because `seen["valid"]` is false.

## PACKET A-0087

SPEC for this flow is UNKNOWN. Rows that need a declared value domain are documentation gaps.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/feature_store.py:214-219` and `src/features/schema_validator.py:21-44` | `_validate_schema` and `validate_or_raise` call `validate_features`, which compares key sets only. `validate_feature_values` (finite floats, no None) exists at `schema_validator.py:46-60` and is not called. A full key set of NaNs passes, and `process` then stamps integrity `"real"`. | The store's schema check should state whether non-finite values are legal. The module header of `schema_validator.py` says they are rejected. That contract and this call disagree. DOCUMENTATION GAP against the UNKNOWN packet spec; the call split is visible in source. | `{k: float("nan") for k in CANONICAL_FEATURES}` plus the required OHLCV keys. `_validate_schema` returns. UNVERIFIED by execution. | Med | 92 | Call `validate_feature_values` from both store validators, or change the module header so key-set is the whole contract. |
| 2 | `src/core/feature_store.py:202-219` | The same missing-key condition raises `FeatureValidationError` from `validate_or_raise` and `ValueError` from `_validate_schema`, which is what `process` uses. | One public exception type for one schema failure. | A features dict missing one canonical key. `except FeatureValidationError` around `process()` does not catch it. | Low | 95 | Raise `FeatureValidationError` from `_validate_schema`. |
| 3 | `src/core/feature_store.py:36-40` | `to_dict` returns the live `self.features` dict. `FeatureFrame` is frozen, so the binding is fixed and the dict contents stay shared with `_history`. | A logging snapshot should be a copy. | `frame.to_dict()["features"]["atr"] = -1` mutates the stored frame. | Low | 90 | `"features": dict(self.features)`. |
| 4 | `src/core/feature_store.py:197-200` | A missing `volume_ratio` is set to `1.0` and a warning is logged. Validation then sees the key. | UNKNOWN spec: say whether `1.0` is the registered missing-volume sentinel or a fabricated FM-062 ratio. DOCUMENTATION GAP. | Auxiliary without `volume_ratio`. The frame's ratio is `1.0` ("at the average"). | Low | 85 | Document the sentinel on the FM-062 node, or fail closed and let the caller supply the ratio. |

Need to see:
- `CANONICAL_FEATURES` length is generated from the ontology (`feature_schema.py:46-47` says dimension 79). This packet's store does not hardcode 48; `process`'s docstring does (see A-0088).
- `_liquidity_sweep_history` is a `deque` with `maxlen=max(10, double_sweep_window)` (`feature_store.py:66`). The history walk in `_compute_derived` is bounded. Resolved.
- Semantic OS grounding UNVERIFIED. No pytest: no High issue.

## PACKET A-0088

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/feature_store.py:154-176` and `:107-116` | Any exception from `causal_structure_at_bar` or `_e01.step` is logged and the feeder values already merged into `d` are kept. `process` then sets `raw["_data_integrity"] = "real"` and `FeatureFrame.integrity = "real"`. The OHLC row is already on `_ohlcv_hist` (`:146-153`). The class docstring says feeder structure is overwritten with delayed-confirmed values. Live auxiliary already carries `swing_high`, `liquidity_sweep`, and the other structure keys (`live_engine_hook.py:670-679`). | A causal failure should refuse the frame. The spec requires point-in-time features. A frame that still holds the feeder structure should not be labeled `real`. | Monkeypatch `causal_structure_at_bar` to raise `RuntimeError`. Auxiliary `swing_high=1.0` and a full canonical key set. The returned frame has `swing_high==1.0` and `integrity=="real"`. | High | 90 | On failure, re-raise, or return a frame whose integrity is `causal_failed` and do not append it to `_history`. |
| 2 | `src/core/feature_store.py:96-99` | The docstring says the frame has 48 names under schema v5.0. `feature_schema.py:46-47` says the generated vector dimension is 79, and `_validate_schema` uses `CANONICAL_FEATURES`. | The docstring should name the generated constant. The runtime check already does. | A reader sizes a buffer to 48. The validator demands the current tuple. Behaviour of `process` follows the tuple. | Low | 93 | Replace the `48` / `v5.0` sentence with "every name in `CANONICAL_FEATURES`". |

Need to see:
- The centered-swing binding itself is F-051 (known). This row is the failure path that publishes feeder values under `integrity="real"`.
- `LevelBook.step` (`?.step`) on the success path. The except wraps it; its formula was not required to judge the swallow.
- Semantic OS grounding UNVERIFIED. The pytest was not executed.

```python
def test_causal_failure_is_not_a_real_frame(monkeypatch):
    """FAILS today: a raised causal_structure_at_bar still returns integrity 'real' with the feeder swing."""
    from core.feature_store import FeatureStore
    from features.feature_schema import CANONICAL_FEATURES

    def _boom(*_a, **_k):
        raise RuntimeError("causal down")

    monkeypatch.setattr(
        "features.causal_structure.causal_structure_at_bar",
        _boom,
    )
    store = FeatureStore(max_history=5)
    aux = {name: 0.0 for name in CANONICAL_FEATURES}
    aux.update(atr=1.0, ema_fast=1.0, ema_slow=1.0, session=1, swing_high=1.0)
    ohlcv = {"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10.0}
    frame = store.process(0, "2024-01-01T00:00:00", ohlcv, aux)
    assert frame.integrity != "real"
    assert frame.features.get("swing_high") != 1.0
```

## PACKET A-0089

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/fusion_engine.py:284-286` via `_clamp` at `:103-104` | A numeric NaN from the scorer passes `float()` and does not enter the `except`. `_clamp` is `max(0.0, min(1.0, x))`. For NaN the inner `min` keeps `1.0` under the usual comparison (`nan < 1.0` is false), and the outer `max` returns `1.0`. | A non-finite scorer result should take the neutral fallback the docstring already uses for `None` and exceptions. | `compute()` returns `{"score": float("nan")}`. `GaussianAdapter.score` returns `1.0`, a full-confidence input to `FusionEngine.evaluate` (`fusion_engine.py:624`). Numeric result UNVERIFIED by execution. | High | 78 | Before `_clamp`, if the value is non-finite, return `neutral_score()`. |
| 2 | `src/core/fusion_engine.py:280-289` | `None` or any exception becomes `neutral_score()` and is returned as a score. `evaluate` then blends that number (`fusion_engine.py:624-649`). The packet paste says `return 0.5`; the file returns `neutral_score()`. | A failed mandatory gaussian layer should fail the evaluate path closed, with a missing-engine or error reason, so a dead scorer is visible to the completeness gate. | Scorer raises `RuntimeError`. The adapter returns the neutral score and fusion continues. `fusion_use_evaluate` is false on `v2_htfcrt_2026_08`, so this is the evaluate path. | Med | 85 | Re-raise, or return a result the caller treats as a missing gaussian engine. |

`FusionConfig.from_section` (`:184-213`) requires every `REQUIRED_KEYS` entry and builds the dataclass from that dict. No separate defect filed there.

Need to see:
- Callers of `GaussianAdapter.score` besides `FusionEngine.evaluate`: `engine_runner.py:436` constructs the adapter; `research` adapters construct it too. Which of those call `score` on a live bar was not executed.
- Semantic OS grounding UNVERIFIED. The pytest was not executed.

```python
def test_gaussian_adapter_nan_is_not_full_confidence():
    """FAILS today if _clamp maps NaN to 1.0. UNVERIFIED until run."""
    import math
    from core.fusion_engine import GaussianAdapter

    class _NanScorer:
        def compute(self, features, candle_idx=0):
            return {"score": float("nan")}

    out = GaussianAdapter(_NanScorer()).score({})
    assert math.isfinite(out)
    assert out != 1.0
```

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Flow review A_batch14 (A-0084 through A-0089), read-only
Decision/Output: Printed seven semantic-review sections. High: zone `passed` never reaches DecisionEngine `valid` (A-0086); FeatureStore causal failure still labeled `real` (A-0088); GaussianAdapter NaN can clamp to 1.0 (A-0089, execution UNVERIFIED). Reply file not written and assistant_project.md not updated: this turn forbids file edits and shell.
Belief Update / ROI / Goal:
  Goal: catch decision-path meaning errors before they are treated as measurement results.
  Belief: the zone hard-gate bit and the DecisionEngine `valid` flag are different fields, so a pass at the cluster gate still arrives as `feature_cluster_similarity_invalid`; the active backtest bypass hides that reason.
  Knowledge ROI: high for the next EngineRunner change; the NaN clamp stays provisional until someone runs the pytest.
  Action: leave production code untouched; a later authorized turn can add the three failing tests and then fix.
Open Questions: Semantic OS grounding not run. NaN/`int(inf)`/`_clamp` results not executed. Live callers that honor `feature_cluster_similarity_invalid` were not re-traced beyond `backtest_v2.py`.
Next Step: an authorized session can run the three pytest sketches and, if they fail as written, fix the wiring under the construction protocol.
---
STATUS: DONE
checked: 2026-10-24
