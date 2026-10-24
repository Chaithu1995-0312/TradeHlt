I'll read the handoff and follow it using only file reads and search, with no edits and no commands.The packet file is six semantic reviews. I'll read the functions around each flow so findings stay tied to the code, not to guesses.## PACKET A-0128

Reviewed the current `ScoringEngine.score` / `_should_trigger_llm` / `_maybe_report` and `InsightReporter.trade_decision`. The packet paste still shows blend weights and floors as literals. In source those numbers are read from `scoring_engine` on `ACTIVE_VERSION` `v2_htfcrt_2026_08` (`blend_*` 0.6 / 0.3 / 0.1, `llm_block_floor` 0.2, `threshold` 0.7, `llm_trigger_margin` 0.05, `model_disagreement` 0.25). That config read is not a finding. No in-repo caller of `ScoringEngine.score` was found. The only constructor found is `ScoringEngine()` (default `mode="deterministic"`).

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/engines/scoring_engine.py:207` and `:228` | In any mode other than `"deterministic"`, `llm` starts at `0.0`. The LLM call runs only when `llm_enabled` and `_should_trigger_llm` are both true. The next test is `llm < llm_block_floor` (`0.2`). An unconsulted LLM is therefore `BLOCK` / `LLM_low_confidence` / `override=True`, and the `0.1` blend term is also `0`. | A skipped LLM is not a low score. The block and the blend weight apply only to a score the LLM actually returned. | `mode="blend"`, `threshold=0.7`, kernel `0.95`, `neural_fn` returns `0.90`. Near-threshold is `abs(0.95-0.7)=0.25 > 0.05`. Disagreement is `0.05 < 0.25`. LLM is not called. Result is `BLOCK` / `LLM_low_confidence`. Blend without that gate would be `0.6*0.95+0.3*0.90=0.84`. | High | 93 | Keep a separate "not run" state. Apply `llm_block_floor` only after a real `llm_score_safe` return. Leave the LLM term out of the blend when it was not run. |
| 2 | `src/engines/scoring_engine.py:221-222` | If `llm_score_safe` itself raises, `llm` is set to `1.0`. `llm_score_safe` already catches `Exception` and returns `neutral_score()` (`score_conventions.neutral_score` `0.5`). The outer handler runs when that wrapper raises (including `neutral_score()` raising `ConfigKeyMissingError`). `1.0` clears the block floor and adds `0.1` to the blend. | A missing key fails fast (`RuntimeError` / `ValueError`). An LLM failure stays the wrapper's neutral abstention. | Force `neutral_score()` to raise. Non-deterministic `score()` returns `llm=1.0` and does not raise. Ordinary `llm_score()` failures do not hit this branch. That part was read, not executed. | Med | 82 | Delete the outer `except`, or re-raise. Do not substitute `1.0`. |
| 3 | `src/engines/scoring_engine.py:213-216` | Any `neural_fn` exception becomes `neural=0.0`. That value is a real input to disagreement, to `neural_weak_ceiling` (`0.3`), and to the `0.3` blend weight. | A failed neural call is surfaced. It is not stored as a confident zero. | `neural_fn` raises, kernel `0.50` (below `0.7`), LLM returns `0.5`. Decision becomes `BLOCK` / `weak_confluence`. | Med | 86 | Fail the score, or mark neural missing the same way as finding 1. |

Need to see:
- None for the three rows above. `llm_score_safe` (`src/config_layer/llm_scorer.py:283-309`) and `scoring_engine` in `configs/production/v2_htfcrt_2026_08.json` were read.
- Not executed: no pytest and no interpreter. Branch outcomes above are from the source. The `1.0` path's reach when the config section exists is UNVERIFIED at runtime.

```python
def test_unconsulted_llm_does_not_block_agreeing_scores():
    eng = ScoringEngine(mode="blend", threshold=0.7, llm_trigger_margin=0.05)
    out = eng.score({}, 0.95, sub_scores={})
    # neural_fn is None so neural stays 0.0 — use a stub that returns 0.90
    eng.neural_fn = lambda features: 0.90
    out = eng.score({}, 0.95, sub_scores={})
    assert out["reason"] != "LLM_low_confidence"
    assert out["decision"] != "BLOCK"
```
This fails on current code: `llm` stays `0.0` and `0.0 < 0.2`. Not executed this session.

## PACKET A-0129

`__init__` fail-fast via `tunables("tradenet_meta_blend", ...)` matches the config rule. `_load`'s documented fail-open when torch is missing or `get_active_tradenet()` is `None` is not a finding. F-060 is not this loader. The constant neutral score below is this function's success path failing closed into that fallback.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/engines/tradenet_meta_engine.py:245-251` and `src/training/trainer.py:866-872` | `version = get_active_tradenet()` with no instrument. `TradeNetRegistry.get_active` returns the first `__active__` value. On disk that is `"v5_auto_2026_06_eth"`. `load_model` does `MODELS_DIR / name` (`Path("models") / version`). The registry row's `model_file` is `models\ETHUSDT\20260519_113806\tradenet_v5_auto_2026_06_eth.pth`. The `except` sets `_load_failed` and later `base_p_win` stays the neutral constant. | Load `entry["model_file"]` for the instrument being scored. A registered model that is on disk becomes `self._model`. | Active map `{"ETHUSDT": "v5_auto_2026_06_eth"}` and a call for any symbol. `load_model` is invoked with `"v5_auto_2026_06_eth"`, not the stored `model_file`. | High | 94 | Resolve the registry entry and pass `model_file`. Pass `instrument` into `get_active_tradenet`. |
| 2 | `src/engines/tradenet_meta_engine.py:251` | On a successful `load_model` return, the caller unpacks `model, n_features = load_model(version)`. `load_model` returns the module only (`return model`). The unpack raises, the same `except` sets `_load_failed`, and `_n_features` is never the trained width. `TradeNet` has a single child `net`, so iteration does not yield two values. Exception type was not executed. | `load_model` returns `(model, n_features)` or the caller binds one return value and reads `n_features` from the checkpoint or the scaler. | A fake `load_model` that returns one object. `_load_failed` becomes `True` and `_model` stays `None`. | High | 92 | Return a pair from `load_model`, or stop unpacking. |
| 3 | `src/training/trainer.py:40` and `:695-710`, called from `_load` | `N_FEATURES = TRADENET_SCHEMA.n_features`, and `TRADENET_SCHEMA` is `len(CANONICAL_FEATURES)` (`79`, schema v9.0). `_build_model` builds `Linear(N_FEATURES, 32)`. The file header still says v2 is 35-wide. `load_state_dict` is strict. A pre-v9 checkpoint does not load. The slice in `_inference_base` never runs because construction already failed. On-disk tensor shapes were not opened. | Build the module at the checkpoint's width, then score. Schema growth does not turn every load into the neutral constant. | Any 35- or 38-wide state dict passed through `load_model`. `load_state_dict` raises, `_load` fail-opens, `base_p_win` is `0.5` on every bar. | Med | 84 | Construct `TradeNet` at the stored `n_features`. Keep the input slice only after that load succeeds. |

Need to see:
- `models/tradenet_registry.json` `__active__` and the ETH `model_file` were read. Whether that `.pth` exists on disk is UNVERIFIED.
- `get_active` / `get_active_version` were read (`src/core/model_registry.py:1267-1293`). No remaining unresolved call.
- Not executed: unpack exception class and `load_state_dict` mismatch are UNVERIFIED at runtime.

```python
def test_load_passes_registry_model_file(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        "core.model_registry.get_active_tradenet",
        lambda instrument=None: "v5_auto_2026_06_eth",
    )
    def fake_load(name):
        seen["name"] = name
        return object()
    monkeypatch.setattr("training.trainer.load_model", fake_load)
    eng = TradeNetMetaEngine({"tradenet_meta_blend": {}}, preload=False)
    # preload path also needs the real tunables section; call _load after a built engine
    eng._load()
    assert seen["name"].endswith("tradenet_v5_auto_2026_06_eth.pth")
    assert eng._load_failed is False
```
Fails today: `name` is the version id, and a one-value return also fails the unpack. Not executed.

```python
def test_load_model_return_is_bound(monkeypatch):
    monkeypatch.setattr(
        "training.trainer.load_model",
        lambda name: (DummyModule(), 35),
    )
    # After finding 1 is fixed, a ONE-object return must not be required.
    # Current source expects a pair but production load_model returns one module.
    from training.trainer import load_model
    out = load_model.__wrapped__ if False else None
    import inspect
    src = inspect.getsource(load_model)
    assert "return model, " in src or "return model," in src
```
The production `return model` fails that assertion. Not executed.

## PACKET A-0130

Blend weights, tier cuts, neutral priors, and the timeout are `tradenet_meta_blend` on the active config. The packet paste's literals `0.30/0.20/...` and `_TIMEOUT_MS` are not in the function now. Missing sibling `"score"` keys falling back to the configured neutral prior is the module's stated fail-safe. Not re-reported. Prefix truncation to a stored `n_features` is what `feature_schema.py` tells loaders to do. Not a finding by itself. It is unreachable while A-0129 never sets `_n_features`.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/engines/tradenet_meta_engine.py:283-284` and `:305-306` | `_inference_base` returns `neutral_score` when `_scaler is None`. Otherwise it calls `self._scaler.get("mu")` and `.get("sigma")`. `load_tradenet_scaler` returns `StandardScaler` or `None`. `StandardScaler` stores `_mean` / `_std` and has no `.get`. `AttributeError` is swallowed at `:319-321` and the function returns the neutral constant. `compute` then treats that `0.5` as a real `base_p_win`. | Use `StandardScaler.transform_one`. A missing scaler follows that loader's contract (raw features) or fails visibly. It does not look like a model probability. | Inject `_model` as a module, `_scaler=StandardScaler.from_dict({"mean":[0.0], "std":[1.0], "n_features":1})`, `_n_features=1`, and a one-key feature dict that survives extraction. `_inference_base` returns `0.5` and the module is not called. | High | 93 | Branch on `StandardScaler`: `transform_one`, then the forward pass. Do not call `dict.get` on it. |
| 2 | `src/engines/tradenet_meta_engine.py:176` and `:185` and `:188-199` | `cq = max(0.0, min(1.0, cq))` and the same clamp on `alloc_conf`. A NaN input makes `cq` NaN. Those builtins do not reject NaN. Tier tests use `>=`. A NaN fails every `>=` and would land in `POOR` / `NONE` if the clamp leaves NaN. If the first argument of `min(1.0, nan)` is kept, the clamp becomes `1.0` and the tier is `PREMIUM` / `FULL`. Which of those two results the installed interpreter returns was not executed. Either one is a bad risk authority. | A non-finite engine score or feature does not produce `FULL`. Return the explicit fallback, or `NONE` with a non-finite reason. | `gaussian_result={"score": float("nan")}`, other scores `0.0`, model path already returning `0.5`. | High | 80 | If any input is non-finite, return `_fallback_output()` with `risk_authority` `NONE`. |
| 3 | `src/features/dataset_builder.py:64-90` | Docstring requires `validate_features`, `SESSION_MAP`, `TREND_MAP`, a nested candle, and bool checks. `validate_features` is commented out. The candle check builds `candle` with the four keys and then looks for missing keys on that new dict, so it cannot fire. A missing `open` is `KeyError` at `:69`. `session_val` / `trend_val` are computed with `float()` and never used. The vector is `float(features[k])` for `CANONICAL_FEATURE_ORDER`. `FEATURE_SCHEMA` still types `session` and `trend_bias` as `str`. A string session raises inside extraction. `_inference_base` turns that into neutral `0.5`. | One contract: numeric canonical slots, or the map-and-nested-candle contract in the docstring. A type miss raises out of the meta engine instead of becoming `p_win=0.5`. | Features that match `FEATURE_SCHEMA` (`session="london"`, `candle={...}`). `features["open"]` raises `KeyError`, or `float("london")` raises `ValueError`. Caller stores `0.5`. | Low | 90 | Delete the dead candle check and the unused floats, or honor `SESSION_MAP` / `TREND_MAP`. Let extraction errors leave `_inference_base`. |

Need to see:
- `StandardScaler` (`src/training/trainer.py:56-113`) and `load_tradenet_scaler` (`:875-902`) were read.
- NaN clamp result is UNVERIFIED (no interpreter). The non-finite `cq` is in the source.
- No remaining unresolved call in this packet.

```python
def test_standard_scaler_is_applied():
    eng = TradeNetMetaEngine(prod_blend_config(), preload=False)
    eng._load_failed = False
    eng._model = lambda x: x  # stand-in; real test uses a module whose forward records the tensor
    eng._n_features = 1
    eng._scaler = StandardScaler.from_dict({"mean": [10.0], "std": [2.0], "n_features": 1})
    # one-dim extract stub
    called = {}
    eng._inference_base = TradeNetMetaEngine._inference_base.__get__(eng)
    # expectation: does not return the neutral 0.5 solely because .get is missing
    out = eng._inference_base({"x": 12.0})
    assert out != eng._p["neutral_score"] or called.get("ran")
```
On current code `.get` raises and the function returns the neutral score. Not executed. Wire a one-column `extract_feature_vector` stub before treating this as a literal test.

```python
def test_nan_gaussian_does_not_grant_full_authority():
    eng = TradeNetMetaEngine(prod_blend_config(), preload=False)
    eng._load_failed = True
    out = eng.compute(
        {},
        {"score": float("nan")},
        {"score": 0.0},
        {"score": 0.0},
    )
    assert math.isfinite(out["capital_quality_score"])
    assert out["risk_authority"] != "FULL"
```
Not executed. Current clamp has no NaN guard, so at least one assertion fails for either clamp result.

## PACKET A-0131

`min_atr` is required from `engine_runner` (`0.0003` on `v2_htfcrt_2026_08`). The unit test feeds relative `atr=0.001`. That matches close-relative `atr` against a small floor. Not a unit finding. Session names go through `decode_session_ordinal` / `canonical_session_name`. The v4 overlap fix in the comments matches those functions. `int(3.0)` decodes overlap. Not a finding.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/engines/trap_validator_engine.py:70-74` | After the key is present, the only numeric gates are `atr <= 0` and `atr < self.min_atr`. Both comparisons are false for NaN and for `+inf`, so execution falls through. A whitelisted session then returns `score: 1.0`. `EngineRunner.run` vetoes only when `score <= 0`. | A non-finite ATR is `score: 0.0` with an explicit reason. This is the data-integrity gate. | `_VALID_INPUT` from `tests/test_trap_validator_engine_strict_config.py` with `atr=float("nan")` and `session="asia"`, `allowed_sessions` containing `asia`. | High | 90 | Reject unless `atr` is an int or float, finite, `> 0`, and `>= min_atr`. Comparison result was not executed. IEEE comparisons are the basis. |
| 2 | `src/engines/trap_validator_engine.py:66-71` | A present `atr` of `None` or `"0.001"` hits `atr <= 0` and raises `TypeError`. The function's other failures return `{score: 0.0, reason}`. | A bad ATR returns `score: 0.0` and a reason. It does not escape the gate. | Same valid dict with `atr=None`. | Med | 95 | `isinstance` check before the comparison. Return `non_numeric_atr`. |
| 3 | `src/runtime/backtest_v2.py:5235-5253` calling `compute` via `EngineRunner.run` | This row loop builds `input_data` as `{feat: float(row.get(feat, 0.0)) for feat in CANONICAL_FEATURES}` and a context with no `_data_integrity`. Gate 0 requires `_data_integrity == "real"`. Every bar returns `data_integrity_failed`. The CRT path at `backtest_v2.py:4038-4039` does set the sentinel when `feature_vectors` is present. | A canonical feature row that this helper treats as real data either sets the sentinel or the gate is not applied to that helper. | One enriched row passed through `run_engine_on_csv`'s loop (the function that contains line 5235). `adapter` score is `0.0` / `data_integrity_failed`. | Med | 88 | Set `_data_integrity` only after the dataset gate, or stop calling `EngineRunner` from a builder that cannot. |

Need to see:
- Dtype of `feature_vector`'s session slot at `backtest_v2.py:4022`. A Python `float` decodes. An `np.int8` is not an `int` subclass, and `canonical_session_name` would see `"1"`. That dtype was not read off a live vector. UNVERIFIED. Not filed as a defect.
- No packet-unresolved call remains.

```python
def test_nan_atr_is_rejected():
    eng = TrapValidatorEngine({"min_atr": 0.0005, "allowed_sessions": ["asia", "london", "new_york"]})
    row = dict(_VALID_INPUT)
    row["atr"] = float("nan")
    result = eng.compute(row)
    assert result["score"] == 0.0
    assert result["reason"].startswith("non_finite_atr") or result["reason"].startswith("non_positive_atr")
```
Current code returns `{"score": 1.0, "reason": "pass"}` for that row. Not executed.

## PACKET A-0132

SPEC for this module is UNKNOWN. Logging-as-primary-channel in the file header is treated as the module's own contract. No caller of `AlertManager` was required to judge the rows below.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/execution/alert_manager.py:70-85` | `missing_keys` checks key presence only (`src/config_layer/strict_config.py:150-154`). `confidence`, `rr`, and `risk` are then formatted with `.2f` / `.2f` / `.4f`. `None` or a non-number raises `TypeError` after the reject path has been passed. | A non-numeric required field is `sent: False` with a reason, same as a missing key. | `{"symbol":"XAUUSD","action":"BUY","confidence":None,"rr":1.5,"risk":0.01}`. | Med | 96 | After the key check, require `int`/`float` (and not `bool`). On failure return `sent: False`. |
| 2 | `src/execution/alert_manager.py:92-98` | `external_hook` exceptions are logged and `send` still returns `sent: True`. The header says logging is the primary channel and the hook is optional. SPEC is UNKNOWN, so whether `sent` means "log written" or "every channel accepted" is a DOCUMENTATION GAP. | The return names the channel that failed, or the docstring states that `sent` means the log line was written. | `external_hook=lambda *a: (_ for _ in ()).throw(RuntimeError("down"))` with a complete numeric signal. Return is `sent: True`. | Low | 58 | Return `hook_ok: False` or set `sent` from the hook result. Document the chosen meaning. |

Need to see:
- Nothing. `_REQUIRED_SIGNAL_KEYS` is `("symbol", "action", "confidence", "rr", "risk")` at `alert_manager.py:25`. It matches the docstring.

No High issue. No High pytest.

## PACKET A-0133

SPEC is UNKNOWN. `@classmethod` is present at line 105 (`from_dict`) and line 74 (`propose`). The packet's unresolved `cls` is that decorator. `can_transition` allows only `PROPOSED → EXECUTED` and `PROPOSED → TERMINATED`. `__post_init__` then requires `reason` iff `TERMINATED`. Those two gates agree. A new snapshot's `created_at` set from `at` matches the module's "new snapshot" sentence. Not filed as a defect.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/execution/execution_intent_v1_0.py:71-72` and `:115-120` | `from_dict` reads `created_at` with `d["created_at"]` so a missing key raises `KeyError`. The docstring says a blank snapshot must not be rebuilt as `now()`. `""` is present, so indexing succeeds. `__post_init__` treats a falsy `created_at` as missing and writes `_utc_now_iso()`. | An empty `created_at` is a malformed record and raises. A deserialized time is the stored string. | `ExecutionIntentV1.from_dict({"trade_id":"T","state":"proposed","reason":None,"created_at":"","schema_version":"1.0"})`. The object’s `created_at` is the current UTC minute, not `""`. | Med | 94 | In `__post_init__`, raise on a blank `created_at` when the caller passed one. Keep the fill-in only for `propose()` when the argument is `None`. |

Need to see:
- Nothing. `VALID_TRANSITIONS`, `can_transition`, and `_utc_now_iso` were read in the same file.

No High issue. No High pytest.

STATUS: DONE

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Flow review A_batch21 (A-0128..A-0133) read-only
Decision/Output: Semantic review printed only. No file edits and no commands. High: unconsulted LLM blocks ScoringEngine; TradeNet load uses version id not model_file and unpacks one return; scaler .get vs StandardScaler; NaN ATR passes TrapValidator. Runtime results of NaN clamps and torch load were not executed.
Belief Update / ROI / Goal: Goal: catch decision-path semantic breaks before they are treated as strategy edge. Belief: two "constant score" paths are loader/sentinel bugs, not Gaussian F-060. Knowledge ROI: high for the next fix turn. Action: do not retune weights. Not persisted — this turn forbade file edits.
Open Questions: NaN clamp result and on-disk TradeNet tensor shape UNVERIFIED.
Next Step: None in this session. Reply was printed, not written to the outbox.
---
checked: 2026-10-24
