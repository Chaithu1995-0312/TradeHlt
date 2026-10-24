I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is six semantic reviews. I'll read the functions each one cites and only the callers needed to judge a real mismatch.## PACKET A-0104

Execution of these paths was not run. Findings are from the source that was read.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:993-1013` and `:1024-1036`, via `_load` `:973-977` | A JSON parse error or a read error makes `_load` log a warning and return `{}`. `register_dataset` and `register_model` then `_save` that dict. `_save_atomic` replaces `rr_registry.json`. Every previous version, including the active flag, is removed. | A failed load must raise and leave the file unchanged. | Registry holds `v1`. Overwrite the file with `{`. Call `register_model("v2", "m.json", {"n_train": 1})`. The file contains only `v2`. | High | 93 | If `_load` fails, raise. Do not call `_save`. |
| 2 | `src/core/model_registry.py:1024-1035`; callers `scripts/data/build_rr_dataset.py:159-161` and `scripts/training/train_rr_model.py:234-235` | The class docstring says the dataset row and the model row share one version key. The dataset script registers `ver`. The train script, when `--instrument` is set, registers `f"{version}_{instrument.lower()}"` and `register_model` has no instrument argument. A missing key is created with `dataset_file=None`, `n_samples=0`, and `n_features=35`. `CANONICAL_FEATURE_DIM` is 79 (`src/features/feature_schema.py:169`). The first rows of `models/rr_registry.json` already have this split shape (`202505_v2` has `model_file: null`; `v5_auto_2026_06` has `n_samples: 0`, `n_features: 35`). | One version key. The model update keeps the dataset's `n_features`, sample count, and instrument, and records the width of the artifact just written. | `build_rr_dataset --version 202605 --instrument XAUUSD` then `train_rr_model --version 202605 --instrument XAUUSD`. Registry keys are `202605` and `202605_xauusd`. The model row says 35 features and 0 samples. | Med | 88 | Pass the dataset version through, and set `n_features` from the trained artifact. Add `instrument` and `run_id` to `register_model`. |
| 3 | `src/core/model_registry.py:1008-1012` | A second `register_dataset` for the same version builds a new entry. `instrument` and `run_id` are copied only when the new call passes a non-empty value. `metrics`, `model_file`, and `active` are kept. | An update keeps identity fields the caller did not resupply. | `register_dataset("v1", "a.json", 10, 79, instrument="XAUUSD", run_id="r1")` then `register_dataset("v1", "a.json", 11, 79)`. The saved entry has no `instrument` and no `run_id`. | Med | 92 | Start from `existing` and overwrite only the dataset fields. |
| 4 | `src/core/model_registry.py:1003-1005` and `:1033-1035` | `trained_at` is set on the dataset insert and left unchanged when `register_model` updates that same key. `list_versions` sorts on it (`:1072-1074`). | `trained_at` is the time `register_model` writes the model. | Dataset registered on Monday, model registered on Wednesday under the same version. The row still sorts as Monday. | Med | 84 | Set `trained_at` inside `register_model`. |
| 5 | `src/core/model_registry.py:993-1013` and `:1024-1036` versus `promote` `:1041-1043` | Dataset and model registration read-modify-write the same file without `_PROMOTE_LOCK` or `_file_lock`. `promote` holds both. | Every read-modify-write of `rr_registry.json` takes the same lock. | Process A loads inside `promote`. Process B `register_model` saves. Process A saves its stale dict and drops B's model. | Med | 72 | Take the same lock around register load/save. |

Need to see:
- `ZoneGateRegistry.get_active` (`:933-938`) was read. `get_active_zone_gate` is a one-line delegate. The call-graph chain from that name into `register_rr_dataset` is an inferred name collision. The findings above are about the pasted RR functions.
- The `n_features` field inside the model JSON artifact was not opened. The registry literal 35 is what the create path writes.

High test (fails on current code; not executed):

```python
def test_register_model_keeps_existing_rows_when_registry_json_is_corrupt(tmp_path):
    import json
    from core.model_registry import RRModelRegistry
    reg = RRModelRegistry(models_dir=tmp_path)
    reg.register_dataset("v1", "a.json", 10, 79, instrument="XAUUSD")
    reg.reg_path.write_text("{", encoding="utf-8")
    reg.register_model("v2", "m.json", {"n_train": 1})
    loaded = json.loads(reg.reg_path.read_text(encoding="utf-8"))
    assert "v1" in loaded
```

## PACKET A-0105

no findings

`promote_tradenet` (`src/core/model_registry.py:1467-1476`) forwards `version`, `instrument`, `force`, and `max_regression` into `TradeNetRegistry.promote` (`:1170-1176`). The names and defaults match. The omitted one-line getters were read: `get_active_rr` returns `_rr_registry.get_active()`, and the TradeNet getters delegate to `get_active_version` / `get_active_entry`.

Need to see:
- none

No High issues.

## PACKET A-0106

Execution of these paths was not run.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:1314-1323` | `rollback_tradenet` sorts other rows for that instrument by `trained_at` descending and `promote(..., force=True)` activates the first. There is no stored previous-active pointer. A newer row that never passed the auc guard wins over the model that was active before the current one. A second call selects the version just left, because that version now has the newest `trained_at` among the others. The class says it mirrors Gaussian; `rollback_gaussian` (`:647-665`) documents this same rule and this method has no docstring. SPEC is UNKNOWN, so this is a DOCUMENTATION GAP plus a force-promote of a row the guard refused. | Rollback restores the prior active version for that instrument. A newer row that was never active stays inactive. `force=True` applies only to that prior version. | Register `good` (`auc_p_tp1=0.80`, `trained_at=2026-01-01`) and promote it for `X`. Register `rejected` (`auc_p_tp1=0.10`, `trained_at=2099-01-01`) and do not promote it. `rollback_tradenet("X")` returns success and `get_active_version("X")` is `rejected`. | Med | 78 | Persist the previous active version per instrument and promote that key. Document the rule on this method. |
| 2 | `src/core/model_registry.py:1255-1258` | One entry has one `active` bool. Promoting a replacement for instrument A sets that bool false on the current version even when instrument B's `__active__` map still points at the same version. The class docstring says a promotion leaves other instruments untouched. The map entry for B stays; the flag does not. | Deactivating A clears A's map slot and clears `active` only when no other instrument still points at that version. | `promote("v1", instrument="XAUUSD")`, then `promote("v1", instrument="BTCUSDT")`, then `promote("v2", instrument="XAUUSD", force=True)`. `__active__["BTCUSDT"]` is still `v1` and `v1["active"]` is false. | Low | 74 | Treat the per-instrument map as the active bit. Clear the entry flag only when no map value remains. |
| 3 | `src/core/model_registry.py:1205-1206` and `:1217-1218` | `emit_integrity_event` failures are `except Exception: pass`. The promotion still commits. The integrity log can miss `TRADENET_PROMOTE_INSTRUMENT_INFERRED` and `TRADENET_PROMOTE_INSTRUMENT_MISSING`. | A failed audit append is logged with the exception. The promotion result stays a `(bool, str)`. | `emit_integrity_event` raises. `promote("v", instrument=None)` on an entry with no instrument still returns success and writes `__active__["_default"]`, with no integrity line. | Low | 86 | Log the exception at warning. Keep the promotion return. |

Need to see:
- none. `auc_p_tp1` is present on some rows in `models/tradenet_registry.json`. The guard runs only when both sides have the field; the docstring states that skip.

No High issues.

## PACKET A-0107

The packet paste stops before `regime_penalty_unknown` and `regime_accept_percentile_unknown`. The file on disk reads those keys (`src/core/regime_governor.py:155-156`) and uses them at `:255` and `:271`. Findings below are against that file. Active `configs/production/v2_htfcrt_2026_08.json` has `engine_runner.ultron_gate_enabled` false (`:408`), so `EngineRunner.run` uses `_regime_governor_legacy` today. Execution was not run.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/regime_governor.py:238-244` versus `_regime_governor_legacy` `:308-330` | The comment at `:218` says the existing regime rules are preserved. On a neutral tie (`b_score >= t_score`) this method selects breakout. The legacy function selects trap (`equal_score_trap_default`). | A tie selects the same engine on both paths. | `regime="neutral"`, breakout score `0.60`, trap score `0.60`. `evaluate` returns `selected["engine"]=="breakout"`. The legacy helper returns `trap`. | Med | 92 | Use the same tie rule as `_regime_governor_legacy`. |
| 2 | `src/core/regime_governor.py:261-274` | The class docstring says range `0.90` means the top 10%. The candidate is appended, then `idx = int(pct * n)` is taken on that window. For `n=11`, `idx=9`, so the 2nd highest of 11 passes. `tests/test_ultron_gate.py:151-159` locks self-inclusion for an all-equal window, so the prose and the test disagree. | The threshold is the order statistic of the prior window, and the accept count matches the documented top fraction. | Range penalty `0.15`, direction `1`. Seed trap raw scores `0.25, 0.35, 0.45, 0.55, 0.65, 0.70, 0.75, 0.85, 0.95, 1.00` (adjusted `0.10` through `0.85`). On the next date, raw `0.97` (adjusted `0.82`) is allowed. A prior-only 90th percentile of that window is `0.85`. | Med | 76 | Compute the threshold from the window before appending the current score. |
| 3 | `src/core/regime_governor.py:193-194` | The docstring says `cfg` supplies `neutral_min_score`. `evaluate` never reads `cfg`. The module header says the hard neutral floor was replaced by the penalty and the percentile gate, so the ignore matches FIX 1. SPEC UNKNOWN: DOCUMENTATION GAP. | The docstring matches the body: `cfg` is unused. | Any call. `cfg={"neutral_min_score": 0.99}` does not change the result. | Low | 95 | Delete the `neutral_min_score` sentence from the docstring. |
| 4 | `src/core/regime_governor.py:229` and `:263` | A regime string other than `trend`, `range`, or `neutral` uses the neutral engine branch and appends into the neutral deque. Penalty and percentile use the `*_UNKNOWN` constants. `detect_regime` only returns the three names, so the live caller does not send a fourth label. | An unknown label has its own window, or the call fails. | Ten neutral scores of `0.20`, then `evaluate("mystery", ...)` with a high score. The mystery bar is ranked on the neutral sample, and that score stays in the neutral window. | Low | 80 | Give unknown regimes a separate deque, or reject the label. |
| 5 | `src/core/regime_governor.py:211-213` | Any `candle_date` change, including a move backward, zeroes `_daily_count`. The cap is three approvals per consecutive run of one date. | The quota is three approvals per calendar date across the run. | Three passes on `date(2026, 1, 2)`, one bar on `date(2026, 1, 1)`, then three more passes on `date(2026, 1, 2)`. The second visit to 2 January gets a fresh cap. | Low | 68 | Keep a count per date. Reset only the counter for the date being evaluated. |

Need to see:
- none

No High issues.

## PACKET A-0108

Execution was not run. Active config has `engine_runner.debug_mode` false (`v2_htfcrt_2026_08.json:389`), so these methods return before counting.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/signal_audit.py:217-230`, increment at `:161-162` | `check_leak_rates` reports `fusion_passes / total_bars` as "fusion passing". The only writer increments when `final_score >= neutral_score()`. Active config: `score_conventions.neutral_score` is `0.5` (`:9`) and `dual_engine.fusion_min_score` is `0.25` (`:404`). `EngineRunner.run` rejects fusion below `0.25` (`engine_runner.py:930-931`). A bar at `0.30` passes the fusion gate and is not a fusion pass in this ratio. SPEC UNKNOWN on whether the leak line is the no-edge point: DOCUMENTATION GAP. | The warning names the predicate it measures. If the predicate is the fusion gate, the increment uses that gate's accept decision. | One finalized bar with `final_score=0.30` and one with `0.60`. `fusion_pass_rate` is `0.5`. The gate accepted both. | Low | 72 | Increment from the fusion accept flag, or say "score ≥ neutral_score" in the warning. |

`record_zone` (`:138-139`) and `record_fusion` (`:161-162`) do increment the numerators. `record_risk` has no caller under `src/`. `flush` catches `OSError` only; the module invariant states that limit (`signal_audit.py:19`).

Need to see:
- none

No High issues.

## PACKET A-0109

no findings

`update` implements the formula and the OR-gate written at `src/core/signal_belief_tracker.py:15-21` and again at `src/core/engine_runner.py:953`: `approved` when `abs(belief) >= high_conviction_threshold` or `confirm_count >= min_confirmations`. Live direction is restricted to `-1`, `0`, or `1` (`live_engine_hook.py:1128-1131`). `require_all` fails closed on a missing section. Active `engine_runner.signal_belief.enabled` is false (`v2_htfcrt_2026_08.json:412`).

Need to see:
- none

No High issues.

STATUS: DONE

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: T-grok-103 semantic review of packet A_batch17 (A-0104..A-0109), read-only
Decision/Output: Printed the six packet replies. High: RR registry load failure is saved back and wipes rr_registry.json. Other rows are Med/Low (RR version-key split and n_features 35, dataset identity drop, TradeNet rollback-by-trained_at, RegimeGovernor tie and percentile, signal-audit fusion ratio). A-0105 and A-0109 have no findings. No file written. No command run. Execution UNVERIFIED.
Belief Update / ROI / Goal: Goal: keep registry and gate reviews grounded in source. Belief: the RR register path can destroy the registry on a bad read, and the train script's instrument suffix does not join the dataset row. Knowledge ROI: high for the wipe, medium for the rest. Action: leave the reply unpersisted because this turn forbids edits.
Open Questions: Whether rollback-by-trained_at is accepted as the Gaussian mirror. Whether the regime percentile prose or the unit test is the contract.
Next Step: Parent harness persists this reply if it wants the outbox file.
---
checked: 2026-10-24
