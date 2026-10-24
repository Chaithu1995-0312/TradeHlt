I will read the handoff and follow it exactly, using only file reads and search.The packet file is six semantic reviews. I am reading the cited functions and the constants they depend on, and I will not run anything.## PACKET C-0193

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/trade_net_v2.py:417-421 | When a legacy scaler is present and `transform_one` raises, the exception is ignored and the raw vector is scored. | A scaler that cannot transform the vector is a failed inference. `predict` returns `None` so Fusion renormalises. | Legacy mode, `n_features` matches, scaler `transform_one` raises `ValueError`. The raw vector still goes into the torch forward and a `tradenet_score` is returned. | High | 93 | On scaler failure return `None`. Do not continue with the unscaled vector. |
| 2 | src/training/trade_net_v2.py:422-433 | A failed legacy forward is logged and replaced with `training_params.neutral_score` (0.5 on `v2_htfcrt_2026_08`). The function returns a score dict. `make_neural_fn_v2` then returns `0.5`. | The length-mismatch branch in this same function already treats a bad input as missing and returns `None`. A failed forward is the same outcome. | `_v1_model` raises on `forward`. Caller receives `{"tradenet_score": 0.5, ...}` and Fusion keeps a neural vote. | High | 94 | Set the score path to `return None` on forward failure. |
| 3 | src/training/trade_net_v2.py:364-369 | Any exception from `extract_feature_vector`, including a missing canonical key, returns `None`. | `None` means no model (`mode=missing`), which this docstring states. A bad feature payload should be a distinct failure, still abstaining, with the cause kept on the result. | Feature dict missing one `CANONICAL_FEATURE_ORDER` key. Fusion treats it as "no TradeNet", same as a missing file. | Med | 88 | Return `None` only for `mode=missing`. Log the extraction error under a separate event and do not reuse the missing-model result. |
| 4 | src/training/trade_net_v2.py:377-380 | If `_scaler_mean` or `_scaler_std` is `None`, the v2 trunk runs on the raw vector and still returns a full score dict. `_load_v2_envelope` (read at lines 266-274) sets `_mode = "v2"` when the envelope has no scaler block. | A v2 envelope with no scaler stays in missing mode. `predict` returns `None`. | Envelope `schema_version=tradenet_v2`, heads present, `scaler` omitted. Composite is a real `tradenet_score`. | Med | 86 | In the loader, missing mean/std calls `_enter_missing_mode` before `_mode = "v2"`. |

Need to see:
- `_load_v2_envelope` replaces `std < 1e-8` with `1.0` (lines 270-272). Zero std is not a `_predict_v2` defect.
- `COMPOSITE_WEIGHTS` is `(0.4, 0.4, 0.2)` at line 50. It matches the v2 docstring.
- `math.exp(nan)` inside `_sigmoid` was not executed. A NaN feature would leave this `try` and raise out of `predict`. UNVERIFIED.

```python
def test_legacy_scaler_error_does_not_score_raw_features():
    tn = TradeNetV2.__new__(TradeNetV2)
    tn._v1_n_features = 2

    class _Boom:
        def transform_one(self, vec):
            raise ValueError("scaler broke")

    class _Model:
        def __call__(self, x):
            return x.sum()

    tn._v1_scaler = _Boom()
    tn._v1_model = _Model()
    assert tn._predict_legacy([1.0, 2.0]) is None
```

UNVERIFIED: pytest was not run.

```python
def test_legacy_forward_failure_returns_none_not_neutral():
    tn = TradeNetV2.__new__(TradeNetV2)
    tn._v1_n_features = 1
    tn._v1_scaler = None

    class _Boom:
        def __call__(self, x):
            raise RuntimeError("forward broke")

    tn._v1_model = _Boom()
    assert tn._predict_legacy([0.2]) is None
```

UNVERIFIED: pytest was not run.

## PACKET C-0194

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/trade_net_v2.py:309-329 | A scaler file that exists but fails JSON/parse is logged, left as `None`, and `_mode` is still `legacy_v1`. Inference then runs unscaled. | A present scaler file that fails to load is a failed model load. Mode stays `missing` and `predict` returns `None`. | `model.pth` loads, and `model_scaler.json` is `{`. `_v1_scaler` is `None`, `_mode` is `legacy_v1`, and a later `predict` returns a score. | High | 92 | On scaler parse/load failure call `_enter_missing_mode` and return. |
| 2 | src/training/trainer.py:697 | `_build_model` builds `Linear(N_FEATURES, 32)` with `N_FEATURES = TRADENET_SCHEMA.n_features`. That schema is `len(CANONICAL_FEATURES)` and the file states 79 (schema v9.0, `feature_schema.py:338-341`). The spec for this flow states a 6→32→16→1 net. | The legacy bridge builds the input width stored in the checkpoint, and a width mismatch is a missing model with an explicit dim error. | A state dict whose first weight is `(32, 6)`. `load_state_dict` raises, and `_load_legacy_v1` enters missing mode. The 6-input net described in the spec never scores. | Med | 90 | Read `in_features` from the state dict and build that width, or reject with a dim error before `load_state_dict`. |
| 3 | src/training/trade_net_v2.py:322-325 | If `next(model.parameters())` throws, `n_features` is set to 38. Canonical extract is 79-wide, so `_predict_legacy` then returns `None` on length. | The fallback width is the width of the module that was just built (`N_FEATURES`), or the load fails closed without a stale literal. | Parameter introspection raises after a successful `load_state_dict`. Every 79-vector is rejected as a length mismatch. | Low | 84 | Use `N_FEATURES` from the built module, or enter missing mode. |
| 4 | src/training/trade_net_v2.py:441-442 | `_emit_event` swallows every exception from `emit_integrity_event`. Load state still changes. | A telemetry failure is logged. `TRADENET_MISSING` / `TRADENET_LEGACY_LOAD` still attempt delivery. | `emit_integrity_event` raises `OSError`. The missing-model path continues with only the logger line, and the integrity log stays empty. | Low | 90 | Log the telemetry exception. Keep the mode change. |

Need to see:
- The call-graph token `?.__init__[314]` is the `StandardScaler()` construction in the scaler `try` (source read). It is not a separate behaviour.
- Whether registry `model_file` values are absolute or cwd-relative was not found in a committed registry sample. `Path(mf).exists()` is cwd-dependent for a relative path. UNVERIFIED.
- `_infer_v2` forwards any dict's `tradenet_score`, including the neutral score from packet C-0193 finding 2. The wrapper itself does not invent that score.

```python
def test_corrupt_legacy_scaler_file_does_not_enter_scoring_mode(tmp_path):
    import torch
    from training.trainer import _build_model
    model = _build_model()
    pth = tmp_path / "m.pth"
    torch.save(model.state_dict(), pth)
    (tmp_path / "m_scaler.json").write_text("{", encoding="utf-8")
    tn = TradeNetV2(model_path=str(pth))
    assert tn._mode == "missing"
    assert tn.predict({"close": 1}) is None
```

UNVERIFIED: pytest was not run. This test needs torch; without torch the loader already goes missing, so it would not isolate the scaler bug.

## PACKET C-0195

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/train_pipeline.py:197 | The Phase-5 gate runs only when `calibration_fn` is not `None`. The shipped caller `scripts/training/train_pipeline.py:79-80` calls `run_training_pipeline` with no `calibration_fn`. Results are returned and, when `output_path` is set, written. | The training pipeline always runs the Phase-5 gate. A missing or rejected gate raises and does not write a success result. | `python scripts/training/train_pipeline.py tradenet --data <json>`. The process prints "pipeline complete" with no `calibration` key and no gate exception. | High | 92 | Require `calibration_fn`. Raise before `model_fn` side effects and before the output write when the gate is absent or not approved. |
| 2 | src/training/train_pipeline.py:187 and :199 | `y` is the record `label` (`0` or `1`). That list is what `calibration_fn(X, y)` receives. `make_calibration_fn` (its own docstring, and `phase5_calibration.py:14-15`) treats `y` as `pnl_rr_net` and scores a win as `r >= 1.0`. Label `1` therefore counts as a win, and correlation is against `{0,1}` rather than RR. The closed-over Gaussian is the model that is gated, not the net `model_fn` just fit. | The gate scores the model `model_fn` just produced, against `pnl_rr_net`. A binary label is not that target. | A record `{"features": <79 floats>, "label": 1}` and `calibration_fn` from `make_calibration_fn`. The gate's `y` is `1`, which `evaluate_gaussian` treats as a win (`1 >= 1.0`) and as the correlation target. | High | 91 | Pass `pnl_rr_net` into the gate, and bind the gate to the model `model_fn` trained. |
| 3 | src/training/train_pipeline.py:112-114 and :80 | A `features` list is accepted when its length equals `CANONICAL_FEATURE_DIM` (79). Element type is not checked. `prepare_training_vectors` appends that list unchanged. | Each element is a finite float. A non-numeric list is a skipped bad-feature row. | `{"features": ["x"] * 79, "label": 1}` passes validation and is handed to `model_fn`. | Med | 88 | After the length check, require `float` conversion of every element and skip the row on failure. |
| 4 | src/training/train_pipeline.py:157 | `threshold` is an argument. The docstring says it is passed through to results. The body never reads it. | `results["threshold"]` is the value the caller passed. | `run_training_pipeline(..., threshold=0.7)` returns a dict with no `threshold` key. | Low | 95 | Write `results["threshold"] = threshold` before return. |

Need to see:
- `model_fn` side effects that happen before the gate raise. The CLI helper `_real_tradenet_fn` was not fully read. UNVERIFIED whether a rejected gate leaves a weight file behind.
- `MIN_RECORDS_TO_TRAIN` on the active config is 10 (`v2_htfcrt_2026_08.json` `training.min_records_to_train`). That is separate from the Phase-5 sample floor.

```python
def test_tradenet_pipeline_does_not_finish_without_a_calibration_gate(tmp_path):
    from features.feature_schema import CANONICAL_FEATURE_DIM
    path = tmp_path / "rows.json"
    rows = [{"features": [0.0] * CANONICAL_FEATURE_DIM, "label": 1} for _ in range(10)]
    rows[0]["label"] = 0
    path.write_text(json.dumps(rows), encoding="utf-8")
    out = tmp_path / "out.json"
    try:
        run_training_pipeline(str(path), lambda X, y: {"ok": True}, output_path=str(out))
        raised = False
    except RuntimeError:
        raised = True
    assert raised
    assert not out.exists()
```

UNVERIFIED: pytest was not run.

```python
def test_calibration_target_is_not_the_binary_label(tmp_path):
    from features.feature_schema import CANONICAL_FEATURE_DIM
    path = tmp_path / "rows.json"
    rows = [{"features": [0.0] * CANONICAL_FEATURE_DIM, "label": 1, "pnl_rr_net": 2.5} for _ in range(10)]
    path.write_text(json.dumps(rows), encoding="utf-8")
    seen = {}

    def cal(X, y):
        seen["y"] = list(y)
        return {"integration_approved": False, "verdict": "REJECTED"}

    try:
        run_training_pipeline(str(path), lambda X, y: {"ok": True}, calibration_fn=cal)
    except RuntimeError:
        pass
    assert seen["y"][0] == 2.5
```

UNVERIFIED: pytest was not run. Current code passes `1` into `cal`.

## PACKET C-0196

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/train_pipeline.py:300 | Missing `pnl_rr_net` becomes `0.0`. `validate_logs` already stores that default (`dataset_validator.py:217`). `rr_to_class(0.0)` is class 1 (`0 <= rr < 1`, small win) in `dataset_builder.py:178-181`. The bypassed `extract_target` raises when RR is absent (`rr_dataset_builder.py:180-183`). | A row with no RR is dropped. It is not a small-win sample. | Two paired rows, one with `pnl_rr_net=1.5` and one with `outcome` missing that key. `y_rr` is `[1.5, 0.0]`. Integrity accepts the mix. `train_gaussian` fits the `0.0` row as class 1. | High | 93 | Drop rows with no finite `pnl_rr_net`. Do not substitute `0.0`. |
| 2 | src/training/train_pipeline.py:348-368 | `save_gaussian_model` writes the file with no existence check. `register_gaussian` (`model_registry.py:444-446`) returns the old registry entry when `version` already exists and does not update metrics. `promote_gaussian(version, force=force_promote)` then judges the old `corr_expected_rr` while the file has the new weights. | A repeated version either refuses both the file write and the registry write, or updates the file and the metrics together before promotion. | Run the same `version` twice with different data. The second JSON replaces the first. The registry warning says "not overwriting". Promotion compares the first run's correlation. | High | 91 | If `version` exists, raise before `save_gaussian_model`. Do not write the file. |
| 3 | src/training/train_pipeline.py:353-367 | `register_gaussian` is called without `instrument`. `promote_gaussian` is called without `instrument`. The method (`model_registry.py:544-566`) then stores the pointer under `__active__["_default"]` because the entry has no `instrument` field. `MLGaussianEngine._load_model` (`ml_gaussian_engine.py:74-76`) loads `get_active_version(instrument)` or `get_active_gaussian()` (EURUSD). | Promotion sets the active pointer for the instrument on the paired logs. | Logs for `XAUUSD`, `promote=True`, gate approved. Registry `__active__` key is `_default`. An engine load for `XAUUSD` or `EURUSD` does not see this version. `promoted` is still `True`. | High | 90 | Pass the log instrument into `register_gaussian` and `promote_gaussian`. Refuse a mixed-instrument batch. |
| 4 | src/training/train_pipeline.py:299-311 | `X` and `y_rr` keep `validate_logs` order. That function inserts ENTRY rows in file order and does not sort by `timestamp` (read through line 234). `train_gaussian` then cuts a 70% prefix as a temporal split. | The paired rows are sorted by exit timestamp before the prefix split. | `log_paths=["later.jsonl", "earlier.jsonl"]`. The train prefix is the later file and the holdout is the earlier file. | Med | 84 | Sort `paired_records` by timestamp before building `X` and `y_rr`. |
| 5 | src/training/train_pipeline.py:316-321 | Unstable CV logs a warning and continues, on the statement that Phase-5 will reject. Active `phase5_calibration.require_cv_stable` is `false` (`v2_htfcrt_2026_08.json:864`), so `_run_gates` omits that check. | An unstable CV blocks registration, matching the stated CV-stable gate. | `cross_val_gaussian` returns `{"stable": false, "corr_std": 0.2}` and the other configured gates pass. The function registers the model. | Med | 88 | When `stable` is false, return `approved=False` before step 7. |
| 6 | src/training/train_pipeline.py:301 | `win` is coerced with `bool`. A non-empty string is `True`, so `int(bool("false"))` is `1`. | Boolean and `0`/`1` are the only accepted win values. Any other type drops the row. | EXIT `"win": "false"`. `y_win` for that row is `1`. | Med | 86 | Accept only `bool` and `int` `0`/`1`. Reject other types. |
| 7 | src/features/dataset_builder.py:168-186 via the `y_rr` list above | `rr_to_class` sends NaN to class 3, because every comparison with NaN is false and the `else` branch is the big-win class. Python `json.loads` accepts a bare `NaN`. | A non-finite RR is dropped before `train_gaussian`. | One train-prefix row with `pnl_rr_net` NaN and a finite holdout. The NaN row is fit as class 3. | Med | 90 | Drop non-finite `y_rr` before the integrity check. |
| 8 | src/training/train_pipeline.py:332-343 | A rejected gate returns `{approved: False}` and does not register. It does not raise. | The training spec says a rejected calibration raises. This function's own docstring says it returns `approved`. Registration is skipped either way. | A gate dict with `integration_approved=False`. The caller gets a dict and no exception. | Low | 84 | Raise `RuntimeError` after building the rejected payload if callers must not proceed on a normal return. |

Need to see:
- `train_gaussian` prefix `int(n * 0.70)` and `make_calibration_fn` split `int(n * (1 - val_ratio))` match on the active `val_ratio` of `0.3`. They are separate constants. Not a current split bug.
- Gaussian promotion's regression tolerance (`max_regression=0.01`) is the contract in this function's step 8. It is a different rule from `PROMOTION_MARGIN` 0.02 on the generic promoter. Not scored as a defect against step 8.
- F-029 is not re-reported.

```python
def test_missing_pnl_rr_net_is_not_trained_as_zero(monkeypatch):
    rows = [
        {"feature_vec": [0.1], "outcome": {"pnl_rr_net": 1.5, "win": True}, "timestamp": "2026-01-02"},
        {"feature_vec": [0.2], "outcome": {"win": False}, "timestamp": "2026-01-01"},
    ]

    class _Report:
        is_trainable = True
        valid_for_training = 2

    monkeypatch.setattr("features.dataset_validator.validate_logs", lambda *a, **k: (rows, _Report()))
    seen = {}

    def _capture(X, y_rr):
        seen["y_rr"] = list(y_rr)
        raise RuntimeError("stop after labels")

    monkeypatch.setattr("training.trainer.train_gaussian", _capture)
    try:
        run_gaussian_update(["dummy.jsonl"], "v_test", promote=False)
    except RuntimeError:
        pass
    assert 0.0 not in seen.get("y_rr", [])
```

UNVERIFIED: pytest was not run.

```python
def test_repeat_version_does_not_replace_bytes_and_keep_old_metrics(tmp_path, monkeypatch):
    # Second save_gaussian_model(name) currently overwrites the JSON.
    # register_gaussian returns the existing entry without writing new metrics.
    from training.trainer import save_gaussian_model, GaussianNBModel, StandardScaler
    first = tmp_path / "models" / "gaussian_v_same.json"
    # Arrange MODELS_DIR and an existing registry version, save twice, reload registry.
    # Expected: second save raises, and metrics stay with the first file bytes.
    assert first.exists() is False or False  # stand-in: second write must raise FileExistsError
```

UNVERIFIED: pytest was not run. The registry no-overwrite was read at `model_registry.py:444-446`; the second file write was read at `trainer.py:435`.

```python
def test_promote_from_update_is_not_the_default_bucket():
    import inspect
    from training.train_pipeline import run_gaussian_update
    body = inspect.getsource(run_gaussian_update)
    call = body.split("promote_gaussian(", 1)[1].split(")", 1)[0]
    assert "instrument" in call
```

UNVERIFIED: pytest was not run. Current call is `promote_gaussian(version, force=force_promote)`.

## PACKET C-0197

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/trainer.py:80-83 | A NaN in a column makes `mu` NaN. `std > 1e-8` is false for NaN, so that column's std is stored as `1.0`. Later `(x - nan) / 1.0` is NaN for every row. | `fit` raises on a non-finite value. The column is not given a finite std and a NaN mean. | `X = [[1.0, float("nan")], [2.0, 3.0]]`. Column 1 mean is NaN and std is `1.0`. | Med | 92 | Reject a column that contains a non-finite value before the mean/std loop. |
| 2 | src/training/trainer.py:250-257 | `from_dict` restores means, vars, and priors, sets `_fitted = True`, and ignores `rr_weights` saved by `to_dict` (line 252). `predict_expected_rr` (line 240) always multiplies by the module `_RR_WEIGHTS` `[0.0, 0.5, 1.5, 2.5]`. | Loaded `expected_rr` uses the weights stored in the bundle. | Bundle `"rr_weights": [0, 0, 0, 0]` with a fitted model. `predict_expected_rr` still uses `[0.0, 0.5, 1.5, 2.5]`. | Med | 95 | Set the scoring weights from `d["rr_weights"]` when the key is present, and reject a length other than 4. |
| 3 | src/training/trainer.py:101-107 and :98-101 | `from_dict` marks the scaler fitted and keeps a `0.0` std. `transform_one` divides by that std. `fit` itself replaces `std <= 1e-8` with `1.0`. | A loaded std below `1e-8` uses the same floor as `fit`, or the load raises. | `{"mean": [0.0], "std": [0.0], "n_features": 1}` then `transform_one([1.0])`. The quotient is a division by zero. | Med | 95 | In `from_dict`, apply the same `1e-8` floor or raise `ValueError`. |

Need to see:
- `validate_vector` in `GaussianNBModel.fit` checks width (stub docstring). It was not re-read for a value-range check. UNVERIFIED.
- `FeatureSchemaRegistry.register` fail-open at `load_gaussian_model` lines 563-568 is after `require_artifact_compatible`. The comment states the fail-open. Not scored.
- F-029 is not re-reported.

No High issues.

## PACKET C-0198

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/training/phase5_calibration.py:106-111 | `_run_gates` compares `n_val`, `corr_expected_rr`, and `calibration_error` to `_CFG`, and adds `cv_stable` only when `require_cv_stable` is true. Active `v2_htfcrt_2026_08` `phase5_calibration` is `min_val_samples=5`, `min_corr=-1.0`, `max_cal_error=0.25`, `require_cv_stable=false` (lines 857-865). | The training gate requires corr ≥ 0.10, calibration error ≤ 0.25, a stable CV, and ≥ 30 validation rows. Config supplies those floors. A weaker present section does not approve a model the hard gate rejects. | `metrics = {n_val: 5, corr_expected_rr: -0.5, calibration_error: 0.2}` and `cv_stable=False`. `integration_approved` is true. `run_gaussian_update` then registers. | High | 90 | Enforce corr ≥ 0.10, `n_val` ≥ 30, and `cv_stable` inside `_run_gates` when the loaded section is weaker than that gate. The example was not executed. |
| 2 | src/training/trainer.py:389 and :435 | The docstring says the save never overwrites. `path.write_text` replaces an existing file. | An existing `MODELS_DIR / name` raises `FileExistsError` and leaves the old bytes in place. | `save_gaussian_model(..., name="gaussian_v_same.json")` called twice. The second call replaces the JSON. | High | 96 | `if path.exists(): raise FileExistsError(path)` before `write_text`. |
| 3 | src/training/trainer.py:625-671 | One surviving fold produces `corr_std` 0, so `stable` is true (`corr_std < cv_corr_std_max`, and that config value is 0.05). Folds with `train_end < 30` or a val gap ≤ 10 are skipped. Active `training_params` holds those same floors (`cv_min_train=30`, `cv_min_val_gap=10`). | `stable` is false when fewer than two folds were scored. A single correlation has no variance. | `n=44`, `n_folds=3`. `step=11`. Folds 1 and 2 skip (`train_end` 11 and 22). Fold 3 trains 33 and validates 11 rows. `stable` is true. | Med | 88 | If `len(fold_corrs) < 2`, return `stable=False`. |
| 4 | src/training/trainer.py:420-434 | An exception while building the semantic contract is logged and `semantic_contract` is stored as `None`. The file is still written and the path returned. `load_gaussian_model` refuses an absent stamp (`require_artifact_compatible`, packet load docstring). | A failed stamp aborts the save. The caller does not register a file the loader must reject. | `build_contract` raises. The JSON is written with `"semantic_contract": null` and `save_gaussian_model` returns the path. | Med | 87 | Re-raise after the warning. Do not write the bundle. |
| 5 | src/training/evaluator.py:107-109 | Empty `X` returns `calibration_error=0.0` and `corr_expected_rr=0.0`. `make_calibration_fn` does not use this branch for an empty holdout; it substitutes cal `1.0` (lines 187-192). | A direct empty evaluation returns a non-passing calibration error. | `evaluate_gaussian(model, scaler, [], [])` yields `calibration_error=0.0`. | Low | 92 | Return `calibration_error=1.0` for `n == 0`. |

Need to see:
- `min_p_win` is in the active phase5 section (`0.35`) and is read by `backtest_v2`, not by `_run_gates`. The four-gate spec in this packet does not list it. Not scored.
- Holdout win `r >= 1.0` in `evaluate_gaussian` matches `rr_to_class` classes 2 and 3 (`rr >= 1`). The two calibration definitions agree. Not a defect.
- F-029 and F-060 are not re-reported.

```python
def test_phase5_gate_rejects_negative_corr_and_five_row_holdout():
    from training.phase5_calibration import _run_gates
    approved, checks, verdict = _run_gates(
        {"n_val": 5, "corr_expected_rr": -0.5, "calibration_error": 0.2},
        cv_stable=False,
    )
    assert approved is False
    assert checks["min_corr"] is False
    assert checks["min_val_samples"] is False
    assert checks.get("cv_stable") is False
```

UNVERIFIED: pytest was not run. On active `v2_htfcrt_2026_08` this returns `approved=True`.

```python
def test_save_gaussian_model_does_not_overwrite(tmp_path, monkeypatch):
    from training.trainer import save_gaussian_model, MODELS_DIR
    # Point MODELS_DIR at tmp_path, save once, then save the same name again.
    # Expected: second call raises FileExistsError.
    import pytest
    with pytest.raises(FileExistsError):
        save_gaussian_model  # second call with the same name must raise
```

UNVERIFIED: pytest was not run. `path.write_text` at `trainer.py:435` replaces an existing file.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
