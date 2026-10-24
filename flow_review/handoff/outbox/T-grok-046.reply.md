I'll read the handoff and follow it exactly, using only file reads and search.The packet is six semantic reviews. I'll read the cited source and the contracts those functions rely on, and I won't treat anything I can't check by reading as verified.## PACKET B-0178

no findings

Need to see: none. `risk_distance` is `abs(entry - sl)` (`schema.py:137-138`). `recompute_derived` stores `mae_r <= 0` (`schema.py:297-307`). `_detect_reached_r` uses running `mfe_raw >= r * risk`, which matches `horizon_excursion`'s first `fav >= risk` bar (`forward_walk.py:407-412`). Those tests in `tests/research/episodes/test_event_engine.py` were not executed (UNVERIFIED run).

## PACKET B-0179

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/research/episodes/events.py:267 | `register_rulepack` stores the caller's `Rulepack` by reference. `frozen=True` blocks field rebinding, and the `params` dict stays mutable. A later write to `pack.params` changes `RULEPACKS[id]`, `hash()`, and every later `detect` for that id. | A registered id is immutable. Same id must keep producing the same `EventSet`. | `p = Rulepack("x", ("BE_ELIGIBLE",), {"be_mfe_r": 1.0})`; `register_rulepack(p)`; `p.params["be_mfe_r"] = 9.0`. The next `detect` uses 9.0 and a new hash. The same hole exists on the module-level `RULEPACK_V1.params` dict (`events.py:243-250`). Mutation was not executed (UNVERIFIED run). | Med | 92 | Store `MappingProxyType(dict(pack.params))` (and a copied detector tuple) inside `register_rulepack` and on `RULEPACK_V1`. |

Need to see: none.

## PACKET B-0180

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/research/episodes/schema.py:300 | When `entry.tp_price is None`, every post-entry bar gets `distance_to_tp_raw = 0.0`. `tensors.py:57` then reports `distance_to_tp_r == 0` (price sitting on a target). | A missing target has no price distance. `0.0` is already the real "close equals tp" value. | Entry 100, stop 99, `tp_price=None`, close 100 on bar t=1. Derived distance is 0.0 for every later bar, including close 110. | Med | 93 | Leave the distance unset (`None` or omit it) when `tp_price is None`. Do not use 0. |
| 2 | src/research/episodes/events.py:294 | `by_t.get(t, -1)` attaches `bar_index=-1` when a detector emits a `t` that is not on the timeline. `ENTRY` always emits `t=0` (`events.py:116-119`). An episode with no t=0 step still gets an ENTRY on bar -1. | A milestone time that is not on the episode should fail, not look like a real OHLCV index. | `OpportunityEpisode` with `steps=[]` (allowed: `__post_init__` only checks `population`). `detect` returns ENTRY `t=0`, `bar_index=-1`. | Low | 90 | If `t` is absent from `by_t`, raise. Do not default to -1. |

Need to see: none. `?.sha256[2]` is `hashlib.sha256` in `Rulepack.hash` (`events.py:101`).

## PACKET B-0183

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/research/episodes/policy.py:127-129 and :195, :218-219 | `risk <= 0` and `tp_reward_mult <= 0` are both false for NaN, so `_signal` does not raise. `signal_geometry` uses the same `<= 0` test (`forward_walk.py:91-92`) and also does not raise. After the walk, `risk > 0` is false, so `cost_r` and `mfe_r` / `mae_r` are written as 0.0. | A non-finite risk or TP multiple should raise, same as a non-positive one. | `entry_price=nan`, `sl_price=99`, `tp_price=101`. `risk_distance` is NaN, `tp_reward_mult` is NaN, and the label stores `mfe_r=0.0`, `cost_r=0.0`. NaN comparisons were not executed (UNVERIFIED run). | Med | 90 | Reject with `math.isfinite` before the `<= 0` checks. Use that same test for the `cost_r` / `mfe_r` branches. |
| 2 | src/research/episodes/policy.py:218-221 | `mfe_r`, `mae_r`, `rr_net`, and `cost_r` are `round(..., 8)`, and `mae_r` keeps the kernel sign (`mae <= 0`). `clean_labels.builder.label_one_unit` rounds `y_R_net` and `path_mfe_r` to 6 dp and stores `path_mae_r_heat = abs(mae) / risk` (`builder.py:316-321`, `:358-359`). Kernel fields copied straight through (`outcome`, `rr_achieved`, `mfe`, `mae`) use the same `forward_walk` result. | The module contract says labels are field-identical to `clean_labels` on the same unit. | A path with `mae = -0.5` and `risk = 1`. LabelSet `mae_r` is about `-0.5`. The clean-label heat field is `+0.5`. A net R whose 7th decimal is 5 rounds differently at 6 dp than at 8 dp. | Med | 86 | Round the net and the R excursions to 6 dp, and publish adverse R as `abs(mae) / risk` when the consumer is the clean-label field. |

Need to see: none. `_future` (omitted as trivial) keeps `t >= 1` and copies `bar_index` (`policy.py:145-147`), which matches `forward_walk`'s `index > entry_index` guard. Defaults `MAX_FORWARD=40` and `COST_BPS=12` match `clean_labels/protocol.py`. `EntrySnapshot.tp_reward_mult` is `|tp - entry| / risk` (`schema.py:141-148`).

## PACKET B-0184

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/research/episodes/projectors/detection.py:51-53 | Missing or non-finite `tp` becomes `tp_price=None`, and the record is still returned. `rec.get("tp", rec.get("tp1"))` does not fall through when `tp` is present and non-finite. `clean_labels.builder._geometry` (`builder.py:189-197`) returns `None` unless `tp` or else `tp1` is finite. | The two `_geometry` functions select the same unit population. | `{"entry": 100, "sl": 99, "direction": "long", "timestamp": "2024-01-01 00:00:00", "tp": null, "tp1": 102}`. Detection returns `(100, 99, None, "long")`. Clean labels return `None`. A record with neither `tp` nor `tp1` is kept here and dropped there. | High | 96 | Return `None` unless `tp` (or else `tp1`) is finite, using the same branch order as `clean_labels.builder._geometry`. |
| 2 | src/research/episodes/projectors/detection.py:94-106 | After geometry, every remaining record is built. `feature_vector` is stored as `None`. `label_one_unit` returns `bad_features` when the legacy vector is missing (`clean_labels/builder.py:249-251`). | The projector spec says the shared geometry filter is what makes the unit populations identical. | A record with valid entry, stop, tp, direction, and timestamp, and no `features` dict. Detection builds an episode. Clean labels skip `bad_features`. The episode schema also says the vector is joined later by `bar_index`, so this second gate may be intentional. | Med | 70 | Either apply the same feature gate before `build_episode`, or narrow the spec so the shared population is geometry-only. |
| 3 | src/research/episodes/builder.py:110-115 | The global-index guard reads `getattr(bar, "index", i0 + t)`. A bar with no `index` attribute gets `i0 + t`, and the mismatch check passes. | A slice that is not the full series should fail. The comment at `builder.py:107-109` says a re-indexed slice fails loudly. | Pass `candles[100:]` whose elements have no `index`, with `entry.bar_index=0`. The episode records global indexes 0, 1, 2 for bars that are actually 100, 101, 102. | Med | 88 | Require `bar.index`. If the attribute is missing, raise the same mismatch error. |
| 4 | src/research/episodes/projectors/detection.py:102-103 | `atr` is stored on `EntrySnapshot.atr_entry` and a `scores` dict is stored on `engine_scores`. The spec's geometry set is timestamp, direction, entry, sl, tp. F-022's forbidden set (`protocol.py:100-105`) is outcome / rr_achieved / mfe / mae, and those keys are quarantined by `_diagnostics`. | Anything outside entry geometry that is a stream label stays under `metadata.diagnostics`. | A record with `scores: {"outcome_proxy": 1.0}` and `atr: 1.5`. Both land on the canonical entry snapshot. | Low | 68 | Keep `atr` and `scores` in diagnostics unless the spec explicitly allows them as entry context. |

F-076 is already recorded and is not a finding here.

Need to see: none.

High test (fails on current code: detection returns a 4-tuple, clean labels return `None`):

```python
def test_detection_geometry_matches_clean_labels_when_tp_is_absent():
    from research.clean_labels.builder import _geometry as clean_geometry
    from research.episodes.projectors.detection import _geometry as detect_geometry

    rec = {
        "entry": 100.0,
        "sl": 99.0,
        "direction": "LONG",
        "timestamp": "2024-01-01 00:00:00",
        "tp": None,
        "tp1": 102.0,
    }
    assert detect_geometry(rec) == clean_geometry(rec)
```

## PACKET B-0185

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | src/research/episodes/projectors/spine.py:115-117 | `_f("nan")` and `_f("inf")` return those floats. `entry_price is None` is false, and `abs(nan - sl) <= 0` is false, so the row passes `bad_geometry`. `build_episode` and `recompute_derived` only reject `risk <= 0` (`builder.py:91`, `schema.py:276`), which is also false for NaN. A NaN entry is stored and the derived layer is poisoned. `inf` risk becomes 0 R after division. | Non-finite entry or stop is `bad_geometry`, the same rule `_finite` already applies in the detection projector. | `entry_raw="nan"`, `sl="99"`, `direction="long"`, a timestamp that exists in `ts_to_idx`. `project_trade` returns an episode. NaN comparisons were not executed (UNVERIFIED run). | High | 95 | After `_f`, return `bad_geometry` unless both prices are `math.isfinite` and `abs(entry - sl) > 0`. Apply the same test to `tp1`. |
| 2 | src/research/episodes/projectors/spine.py:135-139 | `int(declared_idx)` runs before the `try` that turns `ValueError` into `build_error`. `int(float("nan"))` raises `ValueError`; `int(float("inf"))` raises `OverflowError`. `project_ledger` does not catch either, so one advisory cell aborts the corpus. | `candle_idx` is advisory metadata (`spine.py:17-20`). A bad value is skipped or recorded. It does not stop the ledger. | One row with `candle_idx="nan"` and otherwise valid geometry and timestamp. Exception types were not executed (UNVERIFIED run). | Med | 94 | Compute the offset inside the existing `try`, or ignore a non-finite `candle_idx`. |
| 3 | src/research/episodes/projectors/spine.py:219 | Parity compares `e.direction` to `str(r["direction"]).lower()` with no `strip`. `project_trade` stores `strip().lower()` (`spine.py:111`). | The check uses the same normalization as the projector. | `direction="LONG "` projects as `"long"`. Parity reports a direction mismatch and `ok` is false. | Med | 96 | Compare with `str(r["direction"]).strip().lower()`. |
| 4 | src/research/episodes/projectors/spine.py:218-226 | Parity checks direction, entry, stop, timestamp, and the anchor bar. It never reads `tp_price` or ledger `tp1`. | The docstring says every projected entry reproduces its ledger row. A wrong TP still returns `ok=True`. | Episode built with `tp1="110"`, then `tp_price` replaced with `999` before the call. `ok` stays true. | Med | 92 | Add `tp_price == _f(r.get("tp1"))` to `checks`. |
| 5 | src/research/episodes/projectors/spine.py:275-280 | `_pct` is nearest rank: `int(round((n - 1) * p))`. `metrics_v2` survival uses linear interpolation, `rank = (p/100) * (n - 1)` (`backtest_v2.py:1699-1709`). For n=11, p=0.50 and p=0.90 land on integers, so both formulas match. Python `round` is half-to-even, so n=2 and p=0.50 returns the lower sample here and the midpoint in the summary. | The episode percentile uses the same estimator as `distribution.metrics_v2.survival`. | Two MFE values, 0 and 10. Episode p90 is 10. Summary p90 is 9.0. `delta` exceeds `tol=1e-6`. The n=11 agreement in `test_spine_projector.py` was not re-executed (UNVERIFIED run). The integer-rank coincidence is arithmetic from the two formulas. | Med | 96 | Call the same linear-interpolation percentile `survival` was built with. |
| 6 | src/research/episodes/projectors/spine.py:75-84 | `per_trade_path_parity_executable` is true when any of `PATH_ORACLE_COLUMNS` is present. | Per-trade MFE/MAE parity is executable when the MFE and MAE columns are present. One timing column is not that oracle. | Header contains `bars_to_peak` and not `mfe_price` or `mae_price`. The probe reports the parity as executable. | Med | 93 | Set the flag only when `mfe_price` and `mae_price` are both in `cols`. |

The timestamp join, with `candle_idx` stored as an offset, matches the module contract (`spine.py:17-20`). `mae_rr` on `TradePathStats` is signed `<= 0` (`backtest_v2.py:537`, `:1443`), same sign as `mae_raw / risk`.

Need to see: none.

High test (fails on current code: with an empty timestamp map the reason is `no_candle_ts`, because the NaN pair is not rejected as geometry):

```python
def test_project_trade_rejects_nonfinite_entry_as_bad_geometry():
    from research.episodes.projectors.spine import project_trade

    row = {
        "trade_id": "T1",
        "direction": "long",
        "entry_raw": "nan",
        "sl": "99.0",
        "opened_at": "2024-01-01 00:15:00",
        "tp1": "101.0",
    }
    ep, reason = project_trade(row, [], {}, instrument="T")
    assert ep is None
    assert reason == "bad_geometry"
```

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Semantic review of flow packets B-0178, B-0179, B-0180, B-0183, B-0184, B-0185 (read only).
Decision/Output: Printed the six packet replies. High: detection `_geometry` keeps units clean labels drop when TP is missing or non-finite; spine `project_trade` accepts non-finite entry/stop. Reply file not written. No source edits. No tests executed.
Belief Update / ROI / Goal: Goal: keep episode labels and populations honest before any money test. Belief: the detection/clean-label population split and the spine NaN gate are real spec breaks; B-0178's R detectors match the kernel. Knowledge ROI: high. Action: do not treat those two projectors as the same population until the High tests fail red and are fixed.
Open Questions: Feature-vector gate versus "identical unit population" is only Med at 70%. NaN and half-even round behavior were not executed.
Next Step: Parent handoff can persist this reply. A later turn can add the two failing tests and fix the High lines.
---
STATUS: DONE
checked: 2026-10-24
