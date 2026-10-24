I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file has six reviews. I'll check the source behind the logic questions that the snippets do not settle.## PACKET A-0091

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/fusion_engine.py:103` (`_clamp`), called at `:407` | `max(0.0, min(1.0, x))` turns a NaN score into 1.0. CPython only replaces the running min/max when the comparison is true, and every comparison with NaN is false, so `min(1.0, nan)` stays 1.0. `_extract_score` does not test `math.isfinite`. Runtime result was not executed this session. | A non-finite engine score must not become a full-confidence vote. Reject that engine or fail the fusion closed. | `engine_results` has all four required keys and `crt={"score": float("nan"), "direction": 1}` with the other scores at 0. `score_crt` becomes 1.0 and is weighted into `final_score`. | High | 80 | In `_clamp` / `_extract_score`, if the value is not finite, skip it or return the missing-engine result. Do not pass NaN through `min`/`max`. |
| 2 | `src/core/fusion_engine.py:442-454` | Conflict votes include `feature_cluster_similarity` after that engine has been marked dead (`:426-427`). Under `conflict_resolution_policy="conservative"` (active `v2_htfcrt_2026_08`) a dead engine's direction still returns `final_score` 0. The dead-engine path only zeros the weight (`:521`). | A dead engine is excluded so it cannot suppress the blend. Its direction must not be a veto. | Second call, zone scores `[0.0, 0.0]` so `is_dead()` is true, `crt.direction=-1`, `feature_cluster_similarity.direction=1` (EngineRunner sets direction 1 when `passed` is true), policy `conservative`. Result reason is `directional_conflict` even though the zone weight is 0. | Med | 84 | Drop dead engines inside the direction list, same as `w_zonegate = 0`. |
| 3 | `src/core/fusion_engine.py:442-446` vs `:520-533` | `strategy_consensus` is left out of the conflict set. `EngineRunner` calls `compute(..., regime=current_regime)` (`engine_runner.py:884`). TRENDING and RANGING profiles in the active config give that engine weight 0.10 and still attach a direction. | An engine that has a direction and a non-zero weight participates in the same veto as the other four. | `regime="trend"`, only `crt.direction=1`, `strategy_consensus={"score": 1.0, "direction": -1}`, policy `conservative`. `has_conflict` is false and the SHORT consensus still adds `0.10` to the blend. | Med | 76 | Include `strategy_consensus` in `active_directions` when its weight is > 0. |
| 4 | `src/core/fusion_engine.py:526-528` | The comment says all-zero weights become equal contribution. `0.0 or 1.0` yields 1.0 while the numerator is 0, so the score is 0. | Either average the live scores, or do not claim equal contribution. | All five weights 0, every score 1.0. `weighted_fusion_score` is 0.0, not 1.0. | Med | 95 | If `total_w == 0`, set each live weight to `1/n` before dividing. |
| 5 | `src/core/fusion_engine.py:759` and `:769` | `fuse_strategy_results` gates on the arguments `min_signals=2` and `min_agreement=0.60`. `FusionConfig.min_consensus_signals` / `min_consensus_agreement` (`:169-170`, loaded at `:212-213`) are never read. The spec says thresholds are config. Active values happen to equal those literals, so today's config matches by coincidence. | The completeness and consensus gates use the config fields. | Set `min_consensus_signals` to 5 and call `fuse_strategy_results` with three BUY rows and no explicit `min_signals`. The call does not reject. | Med | 93 | Default the two arguments from `self.cfg.min_consensus_signals` and `self.cfg.min_consensus_agreement`. |

Need to see: none. NaN-to-1.0 was not executed; it follows from the `_clamp` body plus CPython `min`/`max`.

```python
def test_nan_engine_score_does_not_clamp_to_one():
    from core.fusion_engine import _clamp
    assert _clamp(float("nan")) != 1.0
```

Not executed. On the current `_clamp` this assertion fails.

## PACKET A-0092

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/governance_mode.py:71-72` | Advisory mode logs only when `logger` is not None. A false condition with `logger=None` returns and records nothing. The docstring says advisory mode logs a WARNING and continues. | A failed isolation check in advisory mode is always logged. | `GOVERNANCE_MODE=advisory`, `assert_isolated(False, "llm placed an order")`. No warning, no raise. | Med | 95 | If `logger` is None, use a module logger. |
| 2 | `src/core/governance_mode.py:32-34` | A set but unrecognized `GOVERNANCE_MODE` is ignored and the config mode is used. `governance_mode()` says it fails closed. Invalid config values raise (`:47-50`); invalid env values do not. | An explicit env value outside `{strict, advisory}` raises, same as a bad config value. | `GOVERNANCE_MODE=strictt` with config `advisory`. `is_strict()` is false and `assert_isolated(False, ...)` does not raise. | Med | 70 | If the env var is set and the stripped value is not in `_VALID`, raise `ValueError`. |

Need to see: none. The packet's call-graph note says there is no in-repo caller. That does not change the two branches above.

No High issue.

## PACKET A-0093

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/hierarchical_meta_fusion.py:167`, `:219`, `:239`, `:257-287` | Omitted `replay_result` uses `replay_density` 0.0 and `historical_rr` 0.0. Density 0 is below both `p1_density_floor` (0.10) and `p3_density_floor` (0.05), so penalties 0.08 and 0.05 both apply. The blend is `0.5*0.60 + 0 = 0.30`, not the neutral 0.5. Omitted TradeNet uses `allocation_confidence` 0.0, which is below `p5_conf_floor` 0.20, so another 0.05 is applied. The docstring says missing layers default to neutral and the signature defaults those arguments to None. Floors match the packet literals and `v1_multi_2026_03.json` `hmf_fusion`. Hand total, not executed: with the other layers at 0.5, opportunity is about 0.28, so the decision is REJECT. Active `v2_htfcrt_2026_08` has no `hmf_fusion` section; this path runs when params are passed or when a config that has the section is loaded. | Missing optional layers stay at the neutral score and do not take the stale-cluster, low-density, or low-confidence penalties. | `compute(features, {"score": 0.5, "passed": True}, {"score": 0.5})` with `replay_result` and `tradenet_meta_result` left as None and `liquidity_pressure_score` set so `liq_score` is 0.5. `penalties` contains `stale_cluster`, `low_replay_density`, and `low_tradenet_confidence`, and `decision` is `REJECT`. | High | 90 | Use the neutral score for omitted replay RR and density, and skip P1/P3/P5 unless the caller actually supplied that layer. |
| 2 | `src/core/hierarchical_meta_fusion.py:205-207` | `liquidity_distance` is read and copied into the result. `liq_score` is `1 - pressure * weight` only. The module header lists distance as a layer input. | Distance either enters `liq_score` or the header stops listing it as an input to the score. | `liquidity_distance=0` and `liquidity_distance=50` with the same pressure produce the same `opportunity_score`. | Low | 86 | Document distance as telemetry, or fold a bounded distance term into `liq_score`. |
| 3 | `src/core/hierarchical_meta_fusion.py:243-251` | `total_w = sum(w.values())`. Keys other than the six layer names are not in the numerator, so they only inflate the divisor. | Unknown weight keys are rejected, or they are not part of `total_w`. | `weights={"bogus": 5}` on top of the default weights. The raw score is divided by about 6. | Low | 88 | Sum only the six known keys, or raise on an unknown key. |

Need to see: none. Whether CognitiveBus omits those arguments was not traced. The defaults on `compute` are None, and `_compute_inner` treats None as `{}`.

```python
def test_omitted_hmf_layers_are_not_penalized():
    from core.hierarchical_meta_fusion import HierarchicalMetaFusion
    params = {
        "weights": {"zone": 0.2, "liquidity": 0.12, "rr": 0.18, "replay": 0.2, "market_state": 0.15, "tradenet_meta": 0.15},
        "state_scores": {},
        "neutral_score": 0.5,
        "zone_conf_passed": 1.0, "zone_conf_failed": 0.5,
        "default_liquidity_pressure": 0.3, "default_liquidity_distance": 5.0, "liq_pressure_weight": 0.8,
        "replay_blend_winrate": 0.6, "replay_blend_rr": 0.4, "hist_rr_norm_divisor": 2.0,
        "default_trap_probability": 0.3, "default_state_persistence": 0.5, "default_market_state": "TRANSITIONAL_CHAOS",
        "p1_density_floor": 0.10, "p1_penalty": 0.08,
        "p2_trap_floor": 0.60, "p2_slope": 0.50,
        "p3_density_floor": 0.05, "p3_penalty": 0.05,
        "p4_report_floor": 0.01, "p5_conf_floor": 0.20, "p5_penalty": 0.05,
        "convergence_window": 50, "convergence_min_samples": 10,
        "convergence_max_penalty": 0.20, "convergence_std_scale": 2.0,
    }
    h = HierarchicalMetaFusion(0.60, 0.45, params=params)
    result = h.compute(
        {"liquidity_pressure_score": 0.625, "liquidity_distance": 5.0},
        {"score": 0.5, "passed": True},
        {"score": 0.5, "expected_rr": 1.0},
    )
    assert "stale_cluster" not in result.penalties
    assert "low_tradenet_confidence" not in result.penalties
    assert result.decision != "REJECT"
```

Not executed. Current `_compute_inner` sets those penalties and a score under 0.45, so the test fails.

## PACKET A-0094

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:161-165` and `:179-192` | Any `_load` failure logs and returns `{}`. `register` then replaces the file with a registry that contains only the new model. `get_best` on the same failure returns None, so a corrupt file looks empty. | A file that cannot be parsed is left untouched and the call fails. | `registry.json` contains `{not json`. `register("m1", eval_result)` writes a one-entry JSON file. The previous bytes are gone. | High | 95 | On `JSONDecodeError` / `OSError`, re-raise. Do not save over the unreadable file. |
| 2 | `src/core/model_registry.py:174-192` vs `try_promote` at `:213` | `register` is a read-modify-write with no `_PROMOTE_LOCK` and no file lock. `try_promote` holds both, then `register` can save an older snapshot over that write. | Every writer of `registry.json` uses the same lock as promotion. | Promote loads registry A, register loads the same bytes, promote saves B as the only `promoted` model, register saves its older dict. B is no longer promoted. | Med | 86 | Take `_PROMOTE_LOCK` and `_file_lock` inside `register` around load and save. |
| 3 | `src/core/model_registry.py:313` | `get_best` indexes `composite_score` with no type check. A non-dict value or a missing key raises. `_load` will return that JSON because it is valid. | A malformed entry is skipped or reported, not a `KeyError` / `TypeError`. | Registry `{"m": {}}`. `get_best()` raises `KeyError`. | Low | 90 | Skip entries that are not dicts or that lack a numeric `composite_score`. |

Need to see: none.

```python
def test_register_does_not_overwrite_unreadable_registry(tmp_path):
    from core.model_registry import ModelRegistry, EvalResult
    path = tmp_path / "registry.json"
    path.write_text("{not json", encoding="utf-8")
    registry = ModelRegistry(models_dir=tmp_path)
    registry.register("m1", EvalResult(0.5, 0.5, 0.5, 0.5, {}, 10))
    assert path.read_text(encoding="utf-8").startswith("{not json")
```

Not executed. `EvalResult` field order was not checked against the dataclass. Current `register` replaces the file with JSON, so the assertion fails.

## PACKET A-0096

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:739-748` and `:783-788` | `__init__` drops `feature_names` and `schema_checksum` even though the class docstring lists them. `compute` rebuilds the full canonical vector (`build_feature_vector` is one value per `CANONICAL_FEATURES`, dim 79) and `_scale` uses `x[0:n_features]` with no length check. `SCHEMA_V2_FEATURE_DIM` is 35, and `feature_schema.py` records a MACD split that inserted a column and shifted the tail. A shorter model is scored on today's prefix. `MLGaussianEngine` refuses that truncate (`ml_gaussian_engine.py:259-266`). The backtest uses this path when `scorer_mode != "static"` (`backtest_v2.py:2709-2712` → `CRTCalibratedScorer` → `GaussianScorer.compute`). On-disk model width was not read. | Refuse the score unless `len(vector) == n_features` and the names match `feature_names` / the checksum. | Params with `n_features=35` and a feature dict that contains all 79 current keys. `compute` returns a score from the first 35 positions. It does not return None. | High | 82 | Store `feature_names`. Build the vector in that order. Return None, or raise, when the width or the checksum disagrees. |
| 2 | `src/core/model_registry.py:707-710` and `:786-787` | Inference negates `macd_hist_raw` and `macd_hist_z`. The trainer set `phase5_calibration.py:176-179` negates `macd_hist` and does not list the raw or z names. The registry comment says the sets must match. Short `compute` mirrors with `CANONICAL_FEATURE_ORDER`, which has the raw and z names, not `macd_hist`. | The short-side sign flip is the same set the trainer applied. | `direction="short"`, order `["macd_hist_z"]`, value `[1.0]`. Inference returns `[-1.0]`. The trainer lookup of `macd_hist` leaves `[1.0]`. | High | 92 | Point both sets at `macd_hist_raw` and `macd_hist_z`, or negate only the columns the saved `feature_names` actually contain. |
| 3 | `src/core/model_registry.py:800-801` | `except Exception: return None` covers a short vector, a zero variance, a zero scaler std, and a bad class count. `BacktestRunner` applies the p_win gate only when the result is not None (`backtest_v2.py:3948`). A broken model skips that gate. | A schema or numeric failure is a distinct, logged result. It must not look like `NoOpScorer`. | `n_features=1` and `vars=[[0.0]]`. `_predict_proba` hits `log(0)` / division by zero and `compute` returns None. | Med | 90 | Catch schema errors separately, log them, and return a reason code the gate treats as a reject. |
| 4 | `src/core/model_registry.py:901-915` | `ZoneGateRegistry.register` loads and saves with no `_PROMOTE_LOCK`. `promote` (`:921`) holds that lock. | Register and promote share one lock. | Promote and register each load the same dict. Promote saves version B active. Register then saves its older dict. B is inactive. | Med | 84 | Use the same lock pair as `promote` around register's load and save. |

Need to see: the active gaussian JSON `n_features` and `feature_names` were not opened, so whether today's deployed file is shorter than 79 is UNVERIFIED. The missing check is in the function either way.

```python
def test_short_mirror_negates_the_trainer_macd_name():
    from core.model_registry import _mirror_features_for_short
    # Trainer negates "macd_hist" only. On the current name this must not flip.
    assert _mirror_features_for_short([1.0], ["macd_hist_z"]) == [1.0]
```

```python
def test_gaussian_compute_rejects_prefix_of_canonical_vector():
    from core.model_registry import GaussianScorer
    params = {
        "n_features": 1, "n_classes": 4,
        "class_priors": [0.25, 0.25, 0.25, 0.25],
        "means": [[0.0], [0.0], [0.0], [0.0]],
        "vars": [[1.0], [1.0], [1.0], [1.0]],
        "rr_weights": [0.0, 0.5, 1.0, 2.0],
        "scaler_mean": [0.0], "scaler_std": [1.0],
        "feature_names": ["not_a_real_prefix_name"],
        "schema_checksum": "deadbeef",
    }
    scorer = GaussianScorer(params)
    # full canonical dict is built by the caller in the real path; here one key is enough
    # to show a returned score instead of a refusal when names were not checked
    # (KeyError inside build_feature_vector also collapses to None — that is finding 3)
    out = scorer.compute({"close": 1.0}, 0, direction="long")
    assert out is None
```

Not executed. The mirror test fails because `_GMIRROR_NEGATE` contains `macd_hist_z`. The second test is only a refusal check; a complete 79-key dict is required before the prefix bug returns a score rather than None, and that dict was not built here.

## PACKET A-0097

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:919-931` | `promote` flips `active` in `zone_gate_registry.json` and returns `(True, reason)`. It does not read `model_file` and does not write `models/zone_registry.json`. The class docstring (`:869-872`) says promote writes that canonical file so EngineRunner can keep reading it. EngineRunner's default is `feature_cluster_similarity_registry_path` = `models/zone_registry.json` (`engine_runner.py:104`). | A successful promote publishes the versioned model bytes to the path the scorer reads. | Registry entry `{"v2": {"model_file": "models/zone_v2.json", "active": false, ...}}`. `promote("v2")` returns True. `models/zone_registry.json` is unchanged, and `get_active()` is `v2`. | High | 93 | After setting `active`, copy `model_file` onto the configured zone-registry path in the same lock, or point the scorer at `model_file`. |
| 2 | `src/core/model_registry.py:883-887` and `:933-938` | Any read error becomes `{}` after a warning. `get_active` / `get_active_entry` then return None. `promote` returns False because the version is absent. A corrupt manifest is indistinguishable from an empty one, while the file EngineRunner scores is a different path. | A corrupt manifest fails visibly and is not treated as "no active version". | `zone_gate_registry.json` is `{`. `get_active()` returns None. | Med | 92 | Re-raise parse errors. Keep the empty-dict result only when the file is missing. |
| 3 | `src/core/model_registry.py:935-937` | Two `active: true` entries return the first JSON key. `_assert_single_active` is used on save (`:890`), not on this read. | A dual-active file raises, matching the write guard. | `{"a": {"active": true}, "b": {"active": true}}`. `get_active()` returns `"a"`. | Low | 90 | Call `_assert_single_active` in `get_active` and `get_active_entry`, or return None and log the violation. |

Need to see: none.

```python
def test_zone_promote_publishes_canonical_registry(tmp_path):
    import json
    from core.model_registry import ZoneGateRegistry
    model = tmp_path / "zone_v2.json"
    model.write_text('{"zones": []}', encoding="utf-8")
    registry = ZoneGateRegistry(models_dir=tmp_path)
    registry.register("v2", str(model), n_zones=1, n_clusters_requested=1, feature_order=["x"])
    ok, _reason = registry.promote("v2")
    assert ok
    published = (tmp_path / "zone_registry.json").read_text(encoding="utf-8")
    assert json.loads(published) == {"zones": []}
```

Not executed. Current `promote` never creates `zone_registry.json`, so the read raises and the test fails.

STATUS: DONE
checked: 2026-10-24
