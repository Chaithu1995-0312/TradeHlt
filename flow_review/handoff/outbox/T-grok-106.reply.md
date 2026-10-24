I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is six semantic reviews. I’ll read the callees the snippets leave open, then write the reply from the code only.Execution was not run. Findings are from the packet text and from file reads. Packet line numbers are the ones printed in the packet.

## PACKET A-0122

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/engines/live_engine.py:1130-1155 | `alert_from_scores` loads `cfg` via `from_env()` and always calls `send_telegram_alert`. It never reads `cfg.enabled`. `validate()` at 528-529 records `enabled` false as dry run. The same function is still unconditional in the file at 1144-1169. | With `LIVE_ENGINE_ENABLED` not equal to `"1"`, log the alert and do not call Telegram. | Env `LIVE_ENGINE_ENABLED=0`, `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` set, `alert_from_scores("XAUUSD", 2.0, 0.9)`. | High | 90 | If `not cfg.enabled`, return `sent: False` and `suppressed_reason: "kill_switch_disabled"` before `send_telegram_alert`. |
| 2 | src/engines/live_engine.py:1166 | Any non-send is stored as `telegram_error: {err}`. `send_telegram_alert` (packet A-0123 lines 601-603) returns `(False, "not_configured")` when the token or chat id is empty, which `validate()` treats as a supported logged-only mode. | Keep the callee reason so a missing token stays `not_configured`. | `bot_token=""` and `chat_id=""`. The log line says `telegram_error: not_configured`. | Low | 88 | Write `err` through when the send was skipped for configuration. |

Need to see:
- Runtime result of `alert_from_scores`: UNVERIFIED (no command was run). The send call is visible in the packet and at file line 1169.
- `decide_trade` threshold ordering when `LIVE_CONF_MIN` is above `LIVE_CONF_STRONG`. `validate()` does not check that order. The ladder itself is in packet A-0123.

High test (fails on the current function because `send_telegram_alert` is invoked while enabled is false):

```python
def test_alert_from_scores_honours_kill_switch(monkeypatch):
    import engines.live_engine as le
    for key, val in {
        "LIVE_ENGINE_ENABLED": "0",
        "LIVE_RR_THRESHOLD": "1.5",
        "LIVE_CONF_MIN": "0.55",
        "LIVE_CONF_STRONG": "0.60",
        "LIVE_ML_OVERRIDE": "0.75",
        "LIVE_COOLDOWN_SECONDS": "60",
        "LIVE_DEDUP_CANDLES": "4",
        "TELEGRAM_BOT_TOKEN": "token",
        "TELEGRAM_CHAT_ID": "chat",
    }.items():
        monkeypatch.setenv(key, val)
    called = []
    monkeypatch.setattr(le, "send_telegram_alert", lambda *a, **k: called.append(1) or (True, None))
    out = le.alert_from_scores("XAUUSD", 2.0, 0.9)
    assert called == []
    assert out["sent"] is False
```

## PACKET A-0123

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/engines/live_engine.py:920-923 | The feature step imports `build_feature_vector` and `validate_feature_vector` from `features.dataset_builder`, then calls `build_feature_vector(trade_data, lambda_decay=0.05)`. A repo search shows `dataset_builder.py` defines `extract_feature_vector` and has no `build_feature_vector` string. No `def validate_feature_vector` exists under the repo. `feature_pipeline.build_feature_vector` takes the dict only. The `except Exception` turns the import failure into `decision: BLOCK`, `reason: feature_error: ...` on every call. The same import is in the file at line 929. | The pipeline should build the vector with a symbol that exists, and an import failure should not look like a per-trade feature reject. | Any `trade_data` with `symbol` and `session`, engine enabled. | High | 95 | Import the real builder (and a real validator). Do not catch `ImportError` in the per-bar feature handler. UNVERIFIED by execution. |
| 2 | src/engines/live_engine.py:1076-1081 and 789-802 | On the non-BLOCK path, `process` always calls `_maybe_telegram_training_alert`. That helper emits `TRAINING_RECOMMENDED` and calls `TrainingTrigger.mark_fired()` after `should_trigger()`, with no check that Telegram sent. `mark_fired` writes `last_fired_ts` (`training_trigger.py:153-164`). `dry_run` blanks `bot_token` and still calls `process`. | A dry run should leave the training marker and the integrity log unchanged. | The Nth non-BLOCK `dry_run` while cooldown, sample, and drift gates are open. | Med | 88 | Skip step 10 from `dry_run`. This path is latent while finding 1 returns first. |
| 3 | src/engines/live_engine.py:984-988 | The fusion payload sets `ema_momentum_kernel_score` to Gaussian `confidence` and `gaussian_p_win` to `max(probabilities)`, which is the same confidence. `RRFusionLayer._extract_gaussian_fields` (`rr_fusion.py:124`) reads `ema_momentum_kernel_score` as the kernel score. | The kernel-score field should carry the EMA momentum kernel score. Class confidence belongs in `gaussian_p_win` only. | `confidence=0.9` while the live kernel score is `0.2`, and the RR layer is loaded. | Med | 78 | Stop writing confidence into `ema_momentum_kernel_score`. |
| 4 | src/engines/live_engine.py:1035-1036 | `trade_data.get("time_decay_feature", math.exp(-0.05 * int(trade_data.get("candles_since_sweep", 0))))` evaluates `int(...)` on every call. `candles_since_sweep=None` or a non-number raises after the decision is chosen and before the success-path `_log_alert`. File read: `live_engine.py:1044-1050` now skips a missing age; `int(_csr)` at 1048 still raises on a non-number, outside a `try`. | A bad display age should keep the message default and still return the decision. | Packet expression: `{"symbol":"XAUUSD","session":"LONDON","candles_since_sweep": None}` after a passing Gaussian result. Current file: the same dict with `"candles_since_sweep": "x"`. | Med | 93 | Coerce only a numeric age; on failure omit `time_decay`. UNVERIFIED by execution. |
| 5 | src/engines/live_engine.py:1006-1014 and `decide_trade` 579-580 | The step-4 comment says neither ML source can override CRT/Gaussian. Rule 4 returns `WATCH` / `ml_disagrees_positive` when `ml_score > ml_override` and `expected_rr < threshold`, replacing `BLOCK` / `no_edge`. | The comment and the ladder should describe the same decision. | `expected_rr=1.0`, `confidence=0.70`, `ml_score=0.90`, defaults `threshold=1.5`, `ml_override=0.75`. | Low | 95 | Treat `WATCH` as an ML decision change in that comment, or stop letting rule 4 change the label. |

Need to see:
- Runtime import of `features.dataset_builder.build_feature_vector`: UNVERIFIED by execution. The name is absent in that file by search.
- `neural_fn` training scale. `process` scores Gaussian on `scaler.transform_one(vec)` and calls `neural_fn(vec)` on the unscaled vector (996).
- `RRFusionLayer.predict` `final_score` range. The neural branch clamps to `[0, 1]`; `ml_info["final_score"]` is not clamped before `decide_trade`.
- Whether setup dedup is supposed to include direction. `_setup_hash` is `symbol:session:regime` only (713), while `alert_id` (947) includes direction.

High test (fails while the import is wrong: `reason` starts with `feature_error`):

```python
def test_live_engine_process_reaches_inference_boundary(monkeypatch):
    import engines.live_engine as le
    eng = le.LiveEngine(le.LiveEngineConfig(enabled=True, bot_token="", chat_id=""))
    out = eng.process(
        {"symbol": "XAUUSD", "session": "LONDON"},
        gaussian_model=object(),
        scaler=object(),
    )
    assert not str(out["reason"]).startswith("feature_error")
```

## PACKET A-0124

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/llm_scorer.py:290-292 and 202-224 | `llm_score_safe` only counts failures that `llm_score` raises. `llm_score` catches backend failure and returns `1.0` (file lines 202-224). `FAIL_COUNT` stays 0, `CIRCUIT_OPEN` stays false, and `compute` returns `{"score": 1.0}` with no `reason`. The wrapper docstring says neutral `0.5` after repeated failures, and tells callers to read `CIRCUIT_OPEN`. | A dead backend should be visible as abstention, separate from a model score of `1.0`. | A metrics dict while the local server and Groq both fail. | High | 92 | Propagate backend failure into the circuit, and do not publish fail-open `1.0` as a bare score. UNVERIFIED by execution. |
| 2 | src/config_layer/llm_scorer.py:290-304 | `CIRCUIT_OPEN` is written and never read. The next `llm_score` success returns that score and sets `FAIL_COUNT = 0`, leaving `CIRCUIT_OPEN` true. The error log says later calls return the neutral score. The open test is `FAIL_COUNT > _FAIL_COUNT_DISABLE`, so the flag flips on failure N+1. | After the circuit opens, later calls should keep returning the neutral score until an explicit reset. | One raising failure past `_FAIL_COUNT_DISABLE`, then a successful `llm_score`. | Med | 93 | Return neutral immediately when `CIRCUIT_OPEN` is true, before calling `llm_score`. |
| 3 | src/engines/llm_engine.py:28-36 | The log runs outside the `try` and calls `features.get`. The comment at 24-27 says this must not raise on input the handler already accepted. `features=None` makes `llm_score_safe` return neutral, then `features.get` raises `AttributeError`. The file at 29-38 has the same shape. | `compute` should return the score dict for malformed features. | `compute("id", None, {})`. | Med | 94 | Build the log only when `features` is a dict, inside the `try`. |

Need to see:
- The configured integer `_FAIL_COUNT_DISABLE` (`llm_inference_client.py:85` via strict config). The `>` versus the chat helper's `==` comparison was read; the numeric value was not executed.
- Packet `compute` uses a literal `0.5` in the `except` and `.get(key, 0.0)` in the log. The file now calls `neutral_score()` and `.get` without a `0.0` fill. Active `configs/production/v2_htfcrt_2026_08.json` `score_conventions.neutral_score` is `0.5`, so the except-path number matches today. The log key `displacement` has no match in `src/features/feature_schema.py` (the canonical name in this tree is `disp_strength`). That log field is diagnostic only.

High test (fails while a dead backend comes back as a bare `1.0`):

```python
def test_llm_compute_marks_backend_failure(monkeypatch):
    import engines.llm_engine as eng
    import config_layer.llm_scorer as scorer
    monkeypatch.setattr(scorer, "llm_score", lambda metrics, endpoint=scorer.SERVER_URL: (_ for _ in ()).throw(RuntimeError("backend down")))
    # Direct fail-open path: llm_score returns 1.0 and does not raise.
    monkeypatch.setattr(scorer, "llm_score", lambda metrics, endpoint=scorer.SERVER_URL: 1.0)
    scorer.FAIL_COUNT = 0
    scorer.CIRCUIT_OPEN = False
    out = eng.compute("t1", {"win_rate": 0.5}, {})
    assert out.get("reason") or scorer.CIRCUIT_OPEN
    assert not (out == {"score": 1.0})
```

## PACKET A-0125

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/engines/ml_gaussian_engine.py:73-75 | If `get_active_version(instrument)` returns `None`, `or registry.get_active_gaussian()` loads the EURUSD active version (`model_registry.py:637-645`). When that version is non-empty, the info log says the requested instrument resolved to it. | A named instrument with no active model should set `_load_failed` or raise, and should not score with another instrument's bundle. | `GAUSSIAN_INSTRUMENT=XAUUSD` or `config["instrument"]="XAUUSD"`, active map contains only EURUSD. | High | 93 | When `_instrument` is set and its version is missing, do not call `get_active_gaussian()`. |
| 2 | src/engines/ml_gaussian_engine.py:83-89 and 178-187 | A missing registry version or any ordinary exception sets `_load_failed` and clears the model. `compute` then returns a constant score (`0.5` in the packet; `neutral_score()` on the generic fallback in the file). An empty `feature_schema_resolved` takes the same flag (118-128). `FeatureSemanticIncompatible` is stored and re-raised. | Load failure and a missing name order should not look like a Gaussian score. The semantic refusal path already raises. | Empty Gaussian registry, or a version whose bundle has no `feature_schema_resolved`. | Med | 82 | Raise or return a non-score on ordinary load failure. This is the ML loader, separate from the F-060 kernel. |

Need to see:
- `load_gaussian_model` join behaviour when `model_file` is absolute. The packet only strips a leading `models/` segment (100-103). UNVERIFIED by execution.
- `GaussianModelRegistry._load` shape when `active_version` is absent from the registry dict (`entry.get("model_file", f"{active_version}.json")` at 96).

High test (fails while XAUUSD silently binds the EURUSD version):

```python
def test_ml_gaussian_does_not_borrow_eurusd(monkeypatch, tmp_path):
    from engines.ml_gaussian_engine import MLGaussianEngine
    eng = MLGaussianEngine({"instrument": "XAUUSD"}, preload=False)
    monkeypatch.setenv("GAUSSIAN_INSTRUMENT", "XAUUSD")
    monkeypatch.setattr(
        "core.model_registry.GaussianModelRegistry.get_active_version",
        lambda self, instrument: None,
    )
    monkeypatch.setattr(
        "core.model_registry.GaussianModelRegistry.get_active_gaussian",
        lambda self: "eurusd_model_v1",
    )
    eng._load_model()
    assert eng._model_version != "eurusd_model_v1"
    assert eng._load_failed is True
```

## PACKET A-0126

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/engines/ml_gaussian_engine.py:277-278 | `score = 1/(1+exp(-expected_rr))` then `max(0.0, min(1.0, score))`. For `expected_rr` nan, `exp` yields nan, `min(1.0, nan)` stays `1.0` because `nan < 1.0` is false, and `max(0.0, 1.0)` is `1.0`. The return reason is `ml_gaussian`. `extract_model_feature_vector` accepts `float("nan")` (134). | A non-finite RR should take the fallback reason, and the published score should be finite and below a full long vote. | Model returns `(float("nan"), 0.9, [1, 0, 0, 0])`, or one resolved feature is nan. | High | 86 | If `expected_rr` is not finite, return the fallback dict. CPython `min`/`max` with nan was not executed here. |
| 2 | src/engines/ml_gaussian_engine.py:277 and src/training/trainer.py:49 | `_RR_WEIGHTS` is `[0.0, 0.5, 1.5, 2.5]`. A finite probability vector gives `expected_rr` in `[0, 2.5]`, so this sigmoid stays in `[0.5, ~0.924]`. A pure loss class scores `0.5`, the same number as the packet fallback. `conventions.py` treats `neutral_score` as the long/short split. | A loss outcome and a load fallback should not share one score, and a directional consumer should be able to land below neutral. | `probs = [1, 0, 0, 0]` produces score `0.5` with reason `ml_gaussian`. | Med | 68 | Document this output as setup quality, or map RR onto a declared range whose loss end is below neutral. Consumer contract is outside this packet. |
| 3 | src/engines/ml_gaussian_engine.py:249-256 | `direction == "short"` is exact. `Direction.SHORT` is `"SHORT"` (`state_identity.py:82`). `"SHORT"` skips mirroring and still returns reason `ml_gaussian`. The shadow caller passes lowercase `"short"`. | Short orientation should mirror for every short token this repo emits, or reject the token. | `compute(features, direction="SHORT")` with a loaded model. | Low | 80 | Compare a normalised direction, and return a fallback reason for any other token. |

Need to see:
- `_mirror_features_for_short` (`model_registry.py:715-727`) does not require 35 dimensions. It negates names that are present. The `except` at 255-256 hides a real mirror failure and still returns `ml_gaussian`. After `float()` extraction that throw is latent. Not filed as High.
- File `compute` uses `neutral_score()` for the generic fallback (line 204) and still returns a literal `0.5` for schema extract failure and dim mismatch (222-226, 241-245, 266-272). Active `neutral_score` is `0.5`, so those branches match the convention today.
- Sigmoid overflow for a huge negative RR is not reachable from `_RR_WEIGHTS` when probabilities are finite.

High test (fails while nan becomes score `1.0` and reason `ml_gaussian`):

```python
def test_ml_gaussian_nan_rr_is_not_a_full_score():
    import math
    from engines.ml_gaussian_engine import MLGaussianEngine
    eng = MLGaussianEngine({}, preload=False)
    eng._load_failed = False
    eng._semantic_refused = False
    eng._feature_schema_resolved = ["body_ratio"]
    eng._model = type("M", (), {"n_features": 1, "predict_expected_rr": lambda self, x: (float("nan"), 0.9, [1.0, 0.0, 0.0, 0.0])})()
    eng._scaler = type("S", (), {"transform_one": lambda self, v: v})()
    out = eng.compute({"body_ratio": 0.5}, direction="long")
    assert out["reason"] != "ml_gaussian"
    assert math.isfinite(out["score"]) and out["score"] < 1.0
```

## PACKET A-0127

no findings

Need to see:
- Packet `ScoringEngine.compute` lines 145-150 show literal weights `0.4`, `0.4`, `0.2` and a literal `p_win` slope. The file at `src/engines/scoring_engine.py:168-175` reads those from `tunables("scoring_engine", ...)`. That packet excerpt is stale. Not filed.
- The `ImportError` fallback at packet 79-99 (file 101-121) can return nan or a value outside `[0, 1]`, and it ignores the list-shaped zone that `bitnet.zone_cosine_searcher.compute_gaussian_score` accepts. `src/bitnet/zone_cosine_searcher.py` is present, so this branch is the optional-import path. UNVERIFIED whether that import fails in this environment. Not filed.
- Smoke caller `src/bitnet/_smoke_test.py:109-118` passes dict `mu`/`sigma`/`weights` and a vector whose first three slots match that key order. The delegated scorer uses that order. No mismatch on that input.

Runtime for this packet: UNVERIFIED (no command was run).

STATUS: DONE
checked: 2026-10-24
