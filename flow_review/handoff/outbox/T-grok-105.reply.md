I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet is six reviews. I'll read the callees the snippets don't show, then judge only logic that isn't already in each KNOWN list.Review is from the packet text plus the current source of every cited function. No shell and no pytest were run. Anything that needed an execution result is marked UNVERIFIED.

## PACKET A-0147

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | no findings | — | — | — | — | — |

Need to see:
- `?.step[5]` is `LevelBook.step` (`src/features/level_lifecycle.py:65`). It activates levels with `available_at <= i`, then SWEPT (pierce and close back) else BROKEN (close beyond). `sides()` reports swept sides only. That matches `swing_level_sweeps`.
- The pasted FM-025 block (distance to `ref_h` / `ref_l` / `bos_level`, sentinel literal `10.0`) is not the file on disk. `src/features/causal_structure.py:181-202` measures distance to `nearest_active_levels` lagged one bar and takes the NaN sentinel from `resolve_liquidity_nan_sentinel()`. Same level rule as `FeaturePipeline.compute_liquidity_distance` (`src/features/feature_pipeline.py:1236-1271`).
- `liquidity_pressure_score` is called with its default `decay_coeff` (`-0.5`). Active `v2_htfcrt_2026_08` `feature_pipeline.liquidity_decay_coeff` is `-0.5`. Emitted pressure matches the batch path at that value. A later config change would split the two paths. Not scored while the values match.
- `FeatureStore._apply_causal_structure` (`src/core/feature_store.py:175-176`) logs any exception and keeps the feeder values. That function is outside the pasted slice. Whether those feeder values are point-in-time depends on the caller.
- `tests/test_fc1a_swing_causal.py::test_online_causal_matches_batch_on_history` was not executed. UNVERIFIED.

No High issues.

## PACKET A-0115

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | no findings | — | — | — | — | — |

Need to see:
- none. `score = max((high-close)/range, (close-low)/range)` is in `[0.5, 1]` for a non-degenerate candle, and `0` for an invalid structure or a range below `1e-9`. That matches the Candle Polarity Index stated in the module docstring. Fusion reads `score` via `.get`. The `rr_ratio` alias on the success path is the F-048 residual and is not re-reported. Call-graph “no callers” is stale: `EngineRunner` constructs this class (`src/core/engine_runner.py:371`).

No High issues.

## PACKET A-0116

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/engines/ema_momentum_kernel.py:167-177` | When the requested artifact is missing, `_resolve_with_fallback` returns the first name in `_FALLBACK_PRIORITY` (`v1`, then `import_fix_v1`) that is present in `_entries` and has a file. It does not check that entry’s `instrument`. | A fallback model has to be the same instrument as `self.instrument`. Otherwise `load()` should raise, which is what it does when no fallback entry exists. | `__active__["XAUUSD"]` points at a version whose file is absent, and `_entries["v1"]` is an ETHUSDT model whose file exists. `GaussianRegistry(..., instrument="XAUUSD").load()` activates `v1`. `models/gaussian_registry.json` currently contains neither `v1` nor `import_fix_v1` (file search). On that file the branch fail-closes. UNVERIFIED against any other registry path a caller might pass. | Low | 78 | Skip candidates whose raw `instrument` differs from `self.instrument`, then raise the existing fail-closed `RuntimeError`. |

Need to see:
- none. `mu`/`sigma` defaulting to `0`/`1` inside `_normalize_registry_entry` is F-060 and is not re-reported. `GaussianRegistry.sigma` (`:200-202`) already replaces a non-positive registry sigma with `1.0`.

No High issues.

## PACKET A-0117

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/engines/ema_momentum_kernel.py:286` | `_load_registry` falls back to mu `0` / sigma `1` only for `FileNotFoundError` and `RuntimeError`. `json.JSONDecodeError`, `ValueError` (registry JSON is a list), `TypeError` (`mu` is JSON null inside the normalizer), and `UnicodeDecodeError` propagate out of `compute`. | The function’s own fallback contract: a registry that cannot be loaded logs `GAUSSIAN_NO_MODEL` and scores with the config/default mu and sigma until the file mtime changes. | Truncate `models/gaussian_registry.json` by one byte and call `compute` with a canonical-length feature dict. `json.load` raises. The bar errors instead of returning a score. UNVERIFIED by execution. | Med | 88 | Catch `(OSError, ValueError, TypeError)` around `GaussianRegistry.load()`, and use the same miss-cache path already used for `RuntimeError`. |
| 2 | `src/engines/ema_momentum_kernel.py:388-392` | If `ema_fast == ema_slow` and `momentum_score == 0.0`, `compute` returns `neutral_score()` (`score_conventions.neutral_score` is `0.5` on `v2_htfcrt_2026_08`) and never evaluates the kernel. The same point under mu `0` and sigma `1` (the F-060 defaults, not re-reported) is `exp(0) = 1.0`. A momentum of `1e-15` with equal EMAs takes the kernel and scores about `1.0`. | One formula for every finite input. A flat bar and the configured `(mu, sigma)` should determine the score. The exact-zero guard also skips the `ema_slow == 0` raise when both EMAs and momentum are `0`. | `ema_fast=100`, `ema_slow=100`, `momentum_score=0` returns `0.5`. `momentum_score=1e-15` returns about `1.0`. UNVERIFIED by execution. | Low | 74 | Drop the early return, or apply it only to a named synthetic fixture. Let the kernel run, and keep the `ema_slow == 0` raise in front of the division. |
| 3 | `src/engines/ema_momentum_kernel.py:399-407` | A NaN `momentum_score` skips the exact-zero guard (`NaN == 0` is false), `math.tanh` yields NaN, and `math.exp` returns NaN. `round(nan, 4)` stays NaN, outside the declared `[0, 1]`. A `gaussian_sigma` override of `0.0` is returned by `sigma()` (`:347-354`) and the exponent divides by `sigma ** 2`. `GaussianRegistry.sigma` replaces a non-positive registry sigma with `1.0`; the override path does not. | The declared score is a finite float in `[0, 1]`. A non-positive sigma uses the same `1.0` floor as the registry property. A NaN feature fails closed with a reason. | Canonical-length dict with `momentum_score=NaN`, finite equal EMAs. Or `config["gaussian_sigma"]=0`. UNVERIFIED by execution. | Low | 86 | Reject non-finite `ema_fast` / `ema_slow` / `momentum_score` before the kernel. If `sigma <= 0`, use `1.0`. |

Need to see:
- none. The constant-channel result under mu `0`, sigma `1`, and saturated `tanh(momentum_score)` is F-060 and is not re-reported. `direction` is ignored by the docstring on purpose.

No High issues.

## PACKET A-0118

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | no findings | — | — | — | — | — |

Need to see:
- none. `_ZONE_COUNTERS["block_reason_dist"]` stores ints (`src/engines/feature_cluster_similarity.py:38-42` and `:287-288`). `dict(...)` is a real snapshot of those ints. A concurrent writer resizing that dict during the copy was not executed. UNVERIFIED.

No High issues.

## PACKET A-0120

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/engines/live_engine.py:389-410` | `allowed` becomes true when any zone has `score >= threshold`. `score`, `threshold`, and `zone_id` stay on the zone with the strictly highest score. Those three fields can describe a zone that failed its own threshold while `allowed` is true and `reason` is `zone_passed`. | `threshold` and `zone_id` belong to the decision `allowed` reports. A caller that checks `score >= threshold` gets the same pass/fail as `allowed`. | Two zones, features `[0.0]`. Zone A: `mu=[0.668]`, `sigma=[1]`, `weights=[1]`, `threshold=0.90` → score about `0.80`, fails. Zone B: `mu=[1.011]`, `sigma=[1]`, `weights=[1]`, `threshold=0.50` → score about `0.60`, passes. Return is `allowed=True`, `score≈0.80`, `threshold=0.90`, `zone_id` of A. `0.80 < 0.90`. The live spine uses `top_scores` (`src/engines/zone_cluster_score.py:60-67`) and does not read `allowed`. UNVERIFIED by execution. | Med | 90 | When a zone passes, keep a separate passing id and threshold. Set the returned threshold from that zone whenever `allowed` is true. |
| 2 | `src/engines/live_engine.py:357-363` | If `compute_gaussian_score` cannot be imported, `check` returns `allowed=True`, `score=1.0`, reason `bitnet_unavailable`. The empty-registry branch in the same function (`:342-354`) blocks every trade and says an unloadable registry must not admit trades. | One policy. The hard-gate branch already blocks when the registry cannot be scored. A missing scorer takes that same `no_zones_fail_closed` return. | Construct `BitNetZoneGate(zones=[a valid mu/sigma/weights/threshold zone])` in a process where `bitnet.zone_cosine_searcher` does not import, then `check([0.0])`. Every vector is allowed. The disk load path imports that module before `check`, so a normal file load does not hit this branch. UNVERIFIED by execution. | Med | 74 | Return `allowed=False`, `score=0.0`, reason `bitnet_unavailable`, and omit `top_scores`, matching the empty-registry branch. |
| 3 | `src/engines/live_engine.py:254-274` | A registry whose zones lack `mu`/`sigma`/`weights`/`threshold`, or an `ImportError` while loading, logs `gate disabled (fail-open)` or `gate disabled` and sets `_zones = []`. `enabled` stays true. `check` then takes `no_zones_fail_closed` and blocks. | The log describes the decision `check` will make. This path blocks, so the log says the gate is blocking. | A JSON registry `{"zones":[{"id":"z"}]}` with no mu/sigma/weights/threshold. The log says fail-open. `check([0.0])` returns `allowed=False`, reason `no_zones_fail_closed`. UNVERIFIED by execution. | Low | 92 | Change the warning text to fail-closed. `ImportError` during load uses the same wording. |

Need to see:
- `cls` in the unresolved list is `BitNetZoneGate.from_path`, which calls `__init__(zone_path=path)`.
- `feature_order` is stored by `_validate_feature_order` and applied by name in `run_feature_cluster_similarity` → `_extract_vector` (`src/engines/zone_cluster_score.py:78-80`). `check` scores the vector it is given, positionally. A permutation of known names is aligned by that caller. Set-membership in the validator is enough for that path.
- On-disk zone records carry singular `weight` as the sample count (`models/zone_registry_v4_2026_07.json`, `"weight": 20708`) and plural `weights` as the feature vector. The underpowered sum uses `weight`. That pairing is consistent.
- `tests/test_zone_gate_min_samples.py` and `tests/test_zone_gate.py` were not executed. UNVERIFIED.

No High issues.

STATUS: DONE
checked: 2026-10-24
