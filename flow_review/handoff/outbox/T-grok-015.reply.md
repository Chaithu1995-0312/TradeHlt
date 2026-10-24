I'll read the handoff and follow it exactly, using only file reads and search.The handoff points at `C_batch12.md`. I'll read every packet and review them from the files only.The batch has six packets. I'll check the source behind the calls the packets leave unresolved.Review is file-read only. Nothing was executed, so runtime results below are unverified. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`.

## PACKET C-0199

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/training/trainer.py:857-859` (packet `851-853`) | When `get_active_tradenet()` is `None`, `save_model` registers the file and calls `promote_tradenet(version)`. `TradeNetRegistry.promote` (`src/core/model_registry.py:1230-1240`) activates that version with no phase-5 read. The listed caller `scripts/training/train_pipeline.py:_real_tradenet_fn` (`:133-137`) passes only in-sample `accuracy` and `n_train`. | Activation follows the phase-5 gate (corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples). A later replacement clears the GOV-3 margin (`PROMOTION_MARGIN` 0.02 at `src/core/model_registry.py:40`). | First save, empty registry, `metrics={"accuracy": 0.51, "n_train": 10}`. The version becomes active. | High | 86 | Keep `save_model` as save plus register. Move `promote_tradenet` to the phase-5 caller after the gate passes. |
| 2 | `src/training/trainer.py:943-945` (packet `937-939` returns `0.5`) | Any inference exception is logged and returned as `_TP["neutral_score"]`. On the active config that value is `0.5` (`configs/production/v2_htfcrt_2026_08.json` `training_params.neutral_score`). | A failed inference stays distinguishable from a real probability. | `extract_feature_vector` raises `ValueError` (missing canonical key). Fusion receives `0.5`. | Med | 90 | Return a dedicated failure signal, or re-raise. |
| 3 | `src/training/trainer.py:857` | The auto-promote guard calls `get_active_tradenet()` with no instrument. `get_active` (`src/core/model_registry.py:1267-1273`) returns the first active version of any instrument. | The guard uses `get_active_tradenet(instrument)` so a first model for that instrument can still be handed to the gated promoter. | EURUSD already active. `save_model(..., instrument="XAUUSD")` registers XAUUSD and skips promotion. | Med | 84 | Pass `instrument` into `get_active_tradenet` and `promote_tradenet`. |
| 4 | `src/training/trainer.py:7` and `:40`, `:936` | The module docstring says `6 → 32 → 16 → 1`. `N_FEATURES = TRADENET_SCHEMA.n_features` and `CANONICAL_FEATURE_DIM` is the literal `79` (`src/features/feature_schema.py:169`). `make_neural_fn` still comments "35-dim". `extract_feature_vector` builds `CANONICAL_FEATURE_ORDER`. | The docstring and the inference comment name the schema width (`TRADENET_SCHEMA` / `CANONICAL_FEATURE_DIM`). The `Linear` layer stays on that width. | A reader wires a 6-vector. `forward` raises a size mismatch inside `train`. | Low | 80 | Update the docstring and the "35-dim" comment. `len(CANONICAL_FEATURES) == 79` was not executed. |

Need to see: none. Resolved by read: `_build_model` uses `N_FEATURES` and a final `Sigmoid` (`trainer.py:702-710`), so `BCELoss` matches a probability head. `StandardScaler.from_dict` ignores the extra `feature_order_hash` key. `promote_tradenet`'s replacement guard is `auc_p_tp1` within `max_regression=0.01`, and that guard is skipped when `auc_p_tp1` is absent (`model_registry.py:1245`). Packet `?.register` / `?.save` / `?.step` are `register_tradenet`, `torch.save`, and `Adam.step`.

`len(CANONICAL_FEATURES)`, torch, and the registry write were not run.

```python
def test_save_model_does_not_promote_without_phase5(tmp_path, monkeypatch):
    import core.model_registry as reg
    import training.trainer as trainer
    promoted = []
    monkeypatch.setattr(trainer, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(reg, "get_active_tradenet", lambda instrument=None: None)
    monkeypatch.setattr(reg, "register_tradenet", lambda *a, **k: {})
    monkeypatch.setattr(reg, "promote_tradenet", lambda version, **k: promoted.append(version) or (True, "first"))
    trainer.save_model(trainer._build_model(), "m.pth", metrics={"accuracy": 0.51, "n_train": 10}, version="v-test")
    assert promoted == []
```

This fails on current code: `promoted` becomes `["v-test"]`. Not executed.

## PACKET C-0200

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/training/training_trigger.py:220-225` | `_cooldown_elapsed` returns `True` for every falsy marker. `_read_marker` (`:231-238`) returns `{}` for a missing file and for `OSError` / `JSONDecodeError`. A corrupt marker takes the first-run branch and opens cooldown. The module docstring (`:54-57`) says a corrupt marker closes the gate. | Missing marker: cooldown open (first run). Unreadable marker: cooldown closed. | `marker.json` contains `{`. `cooldown_hours=6`. `_cooldown_elapsed(6)` is `True`, so a live check can emit `TRAINING_RECOMMENDED` (`src/engines/live_engine.py:783-811`). | High | 92 | Have `_read_marker` signal corrupt separately from missing. Cooldown returns `False` on corrupt. |
| 2 | `src/training/training_trigger.py:265-267` | Integrity timestamps are parsed with `time.strptime(..., "%Y-%m-%dT%H:%M:%SZ")` and converted by `time.mktime(t) - time.timezone`. `mktime` reads the struct as local time. `time.timezone` is the standard offset. The producer writes UTC via `time.gmtime()` (`src/utils/integrity_events.py:79`), and that format matches the `strptime` pattern. | Convert the `Z` struct with `calendar.timegm`. | Host on US Eastern in July. Event `"2026-07-15T18:00:00Z"`. The computed epoch is 3600s early, so an event in the oldest hour of `drift_window_hours` is dropped. Host DST offset was not measured. | Med | 78 | `epoch = calendar.timegm(t)`. |
| 3 | `src/training/training_trigger.py:206-209` | A line that parses as JSON and is not an object hits `rec.get` and raises `AttributeError`. The `except` covers `OSError` only. Both callers catch that and skip the trigger (`backtest_v2.py:4751-4752`, `live_engine.py:812-813`). | A bad line is skipped, or the drift gate returns `(False, 0)`. | One JSONL line `[]` among valid events. `should_trigger` raises. | Med | 93 | `if not isinstance(rec, dict): continue`. |
| 4 | `src/training/training_trigger.py:128-135` | Any exception from `get_prod_section` becomes `ConfigKeyMissingError`. The method docstring says a missing section fails closed. | A missing section raises `ConfigKeyMissingError`. Any other load error keeps its type. | Corrupt production JSON whose loader raises `ValueError`. The caller sees a missing-key error. | Low | 70 | Catch the missing-section error only. |

Need to see: none. `drift_event_kinds` on the active config is a list of three strings (`v2_htfcrt_2026_08.json:570`), so `tuple(...)` keeps those strings. `@staticmethod` is present on `_ts_within_window` (`:257`). The producer timestamp has no fractional seconds.

```python
def test_corrupt_marker_closes_cooldown(tmp_path):
    from training.training_trigger import TrainingTrigger, TrainingTriggerConfig
    marker = tmp_path / "marker.json"
    marker.write_text("{", encoding="utf-8")
    cfg = TrainingTriggerConfig(
        min_new_samples=500, drift_window_hours=24, drift_event_threshold=5,
        cooldown_hours=6, marker_path=marker, opportunity_glob="opportunities.jsonl",
        integrity_log=tmp_path / "integrity_events.jsonl",
        drift_event_kinds=("RR_BYPASS",),
    )
    assert TrainingTrigger(cfg)._cooldown_elapsed(6) is False
```

This fails on current code (`True`). Not executed.

## PACKET C-0201

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/training/training_trigger.py:179-180` and `:235-238` | Corrupt JSON becomes `{}`. `_has_enough_samples` then uses baseline `0`, so `delta` equals the whole file count and the sample gate can open. A JSON array or string is truthy, has no `.get`, and `AttributeError` escapes the `try` (the `try` starts at `:181`). | Corrupt or non-object marker: sample gate closed, no raise. Missing marker: baseline `0` (first run). | Marker text `{`, and `opportunities.jsonl` with 50 lines, `min_new_samples=10`. Returns `(True, 50, 50)`. Marker text `[]` raises `AttributeError`. | High | 93 | If the loaded value is not a `dict`, return `{}` only for the missing file. On parse or type failure, return a closed gate. |
| 2 | `src/training/training_trigger.py:186-187` and `:240-255` | The sample gate is `total - last_sample_count`. The count is every non-blank line under `Path(".").glob(opportunity_glob)`. A shrunk or rotated corpus makes `delta` negative, and the gate stays closed until the new files exceed the old total. Active glob is `logs/**/opportunities.jsonl`. | "New samples since last fire" still opens after a log rotation that drops the cumulative count. | Marker `last_sample_count=100000`, files now contain 600 lines. `delta=-99400`. Gate stays closed. | Med | 88 | Treat `total < baseline` as a reset (baseline = total, gate closed this pass) or count bytes/inodes plus a watermark. |
| 3 | `src/training/training_trigger.py:248-254` | `OSError` on one file is skipped. The parent docstring says any disk error closes the gate. A partial total is returned as success. | One unreadable file closes the sample gate. | Two files match the glob. One raises `PermissionError`. The other has `min_new_samples` new lines. Gate opens. | Med | 74 | Propagate the `OSError`, or return a failure the parent already maps to `(False, baseline, 0)`. |
| 4 | `src/training/training_trigger.py:156-169` | `mark_fired` logs any exception and returns `None`. A failed write leaves the previous marker in place, so cooldown does not start. Callers (`backtest_v2.py:4750`, `live_engine.py:811`) continue as if the fire was recorded. | A failed persist is visible to the caller, and cooldown starts only after a successful write. | `marker_path` parent is a file, so `mkdir` raises. Next `should_trigger` still sees the old timestamp. | Med | 80 | Return `bool`, and have the callers fire only after `True`. |

Need to see: none. Line count versus valid JSON objects is the behaviour the function docstring describes; F-022 (detection stream versus trades) is a different contract and is not re-reported.

```python
def test_corrupt_marker_does_not_open_sample_gate(tmp_path, monkeypatch):
    from training.training_trigger import TrainingTrigger, TrainingTriggerConfig
    monkeypatch.chdir(tmp_path)
    (tmp_path / "marker.json").write_text("{", encoding="utf-8")
    (tmp_path / "opportunities.jsonl").write_text('{"a": 1}\n' * 50, encoding="utf-8")
    cfg = TrainingTriggerConfig(
        min_new_samples=10, drift_window_hours=24, drift_event_threshold=5,
        cooldown_hours=6, marker_path=tmp_path / "marker.json",
        opportunity_glob="opportunities.jsonl",
        integrity_log=tmp_path / "integrity_events.jsonl",
        drift_event_kinds=("RR_BYPASS",),
    )
    opened, _total, _delta = TrainingTrigger(cfg)._has_enough_samples(10)
    assert opened is False
```

This fails on current code (`opened` is `True`). Not executed.

## PACKET C-0036

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/_smoke_test.py:91` | `test_zone_gate` imports `from live_engine import BitNetZoneGate` after inserting `src/` on `sys.path` (`:3`). There is no `src/live_engine.py`. The class is `engines.live_engine.BitNetZoneGate`. | The import is `from engines.live_engine import BitNetZoneGate`. | `py bitnet/_smoke_test.py` from `src/`, as the module docstring says. `ImportError` before the asserts. | Med | 95 | Change the import. The asserts match `BitNetZoneGate.check` for the disabled gate and for an unloadable registry (`live_engine.py:307-353`: `allowed False`, `score 0.0`). |
| 2 | `src/bitnet/_smoke_test.py:124-126` | Opens cwd-relative `train_pipeline.py` and requires the text `def run_bitnet_search`. That symbol is absent from `src/training/train_pipeline.py` and `scripts/training/train_pipeline.py`. There is no `src/train_pipeline.py`. | The check opens the real pipeline module and asserts a function that module defines. | Run from the repo root or from `src/`. `FileNotFoundError`. | Med | 94 | Point at `src/training/train_pipeline.py` and assert a real entry point (`run_training_pipeline` / `run_gaussian_update`). |
| 3 | `src/bitnet/_smoke_test.py:86-87` | `test_stability_checker` prints `PASS` for any `stable` value `StabilityChecker.check` returns. | A failed stability result fails the smoke check. | `check` returns `stable=False`. The function still prints `PASS`. | Low | 90 | `assert stable`. |

`test_zone_validator` matches `ZoneValidator` (`MIN_TRADES=100`, `MIN_AVG_RR=0.30`, `MAX_DRAWDOWN=0.25`, `MIN_WINRATE=0.40`): 150/0.5/0.1/0.55 accepts, `trade_count=50` rejects, `avg_rr=0.1` rejects. `test_gaussian_scoring` and `test_scoring_engine_api` ask for score `1.0` at `mu`. `compute_gaussian_score_from_candidate` and the dict branch of `compute_gaussian_score` (`zone_cosine_searcher.py:257-286`) yield `exp(0)=1` there. Those three functions have no finding. The `1.0` result was not executed.

Need to see: none.

No High issues.

## PACKET C-0037

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/zone_cosine_searcher.py:329-344` | Max drawdown updates only while `peak > 0`. `peak` starts at `0`. The whole path before the first positive cumulative RR contributes `0`. The value is then clamped to `[0, 1]`. | Peak-to-trough drawdown includes a loss sequence that happens before the curve first goes positive, so a zone that dug a hole and recovered still shows that hole. | Matched RR `[-1, -1, 3]`. Reported `max_drawdown` is `0.0`. `ZoneValidator.MAX_DRAWDOWN` is `0.25`, so the drawdown check does not reject. | Med | 88 | Seed the high-water mark so an initial decline is visible (absolute R drawdown, or start peak at `0` and record the drop once equity is negative). |
| 2 | `src/bitnet/zone_cosine_searcher.py:184-187` and `:219` | The prose says "weighted product". The equation and the return value are `sum(w*g)/sum(w)`, clamped to `[0, 1]`. | The prose names the weighted mean the code computes. | One feature at `mu` (`g=1`) and one many sigmas away (`g≈0`), equal weights. Score is about `0.5`. A product of the same terms is about `0`. | Low | 93 | Replace the word "product" with "weighted mean". |
| 3 | `src/bitnet/zone_cosine_searcher.py:313-317` | The loop indexes `y_rr[i]` and `y_win[i]` with no length check against `X`. | Unequal lengths raise a stated error before any partial metric is returned. | `X` has 3 rows, `y_rr` has 2, and the third row scores above `threshold`. `IndexError`. | Low | 90 | Reject when `len(X)`, `len(y_rr)`, and `len(y_win)` differ. |

`test_evaluate_subset` only checks `trade_count > 0` and bounds on `winrate` and `max_drawdown`. With seed 99 that `trade_count` was not executed. `ZoneCandidate` clamps sigma to `>= 1e-9` and aligns features by dict insertion order, which matches the smoke vectors `(depth, body, disp)`.

Need to see: none.

No High issues.

## PACKET C-0038

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/adapters.py:44-49` | `c != c` rejects NaN. `+inf` fails that test, passes `c > 1.0`, and `min(1.0, inf)` stores confidence `1.0`. `-inf` stores `0.0`. The comment on that branch says the clamp is for non-finite safety. `Prediction` (`runtime_types.py:49-61`) does not check the range. | Non-finite confidence raises. Finite values outside `[0, 1]` may still clamp. | `HeadOutputs(confidence=float("inf"))`. The returned confidence is `1.0`, which clears a `0.55` hard-reject gate. | High | 90 | Raise `ValueError` when `c` is not finite (`math.isfinite`), then clamp finite outliers. |

`ResearchAdapter.adapt` (`:93-99`) keeps the raw float, including NaN. That adapter's contract is the full head map, so this review leaves it as a separate consumer. `context` is unused on both adapters. `IdentityAdapter.adapt` is outside the packet body; its `__init__` delegates to `CrtGateAdapter`, so the inf path above applies once `adapt` runs.

Need to see: none. Packet unresolved `bitnet.runtime_types.Prediction` was read.

```python
def test_crt_gate_adapter_rejects_infinite_confidence():
    from bitnet.adapters import CrtGateAdapter
    from bitnet.runtime_types import HeadOutputs
    adapter = CrtGateAdapter(schema_version="s", feature_dim=1)
    try:
        pred = adapter.adapt(HeadOutputs(confidence=float("inf")))
    except ValueError:
        return
    assert pred.confidence != 1.0
```

This fails on current code: `adapt` returns `confidence == 1.0` and does not raise. Not executed.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
