I'll read the handoff and follow it with file reads and search only, leaving every file untouched.The packet file ends at B-0144. I’ll check the source behind each packet and look for a KNOWN list before judging.## PACKET B-0139

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/band_validation.py:201-206` | When `_persistence_rate` returns NaN (`n <= k`, or no labelled code in the first `n - k` positions), each null rate is rewritten to `0.0` and `0.0 >= NaN` is false, so `ge` stays 0 and `p = 1/(n_perm+1)`. | `p` is `P(null_rate >= real_rate)` only when `real_rate` is defined. An undefined rate stays a non-rejection (`p = 1.0`, or NaN) and `null_mean` stays undefined. | `labels = [None]*100`, `k = 4`, `n_perm = 99`. `real_rate` is NaN, `n_valid` is 0, `p` is 0.01. `evaluate_partition` still returns `NOT_SUPPORTED` because `NaN > null_mean` is false (`band_validation.py:364-365`). The published `p` still reads as sticky. | Med | 86 | If `real` is non-finite or `m == 0`, skip the permutation loop and return `p = 1.0` with `null_mean` NaN. |

Need to see: none. `BandSpec.__post_init__` (`band_validation.py:59-66`) rejects unsorted, duplicate, and wrong-length edges, so `assign_bands` does not index off the end on a constructed spec. `persistence_target` (`transition_target.py:84-89`) matches the k-step window. Tie-break uses `spearman_rho`, which is the monotonicity statistic (`forward_return_battery`, `band_validation.py:290-291`).

Execution: UNVERIFIED (no code was run).

## PACKET B-0140

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/candle_state/encoder.py:171-176` | Prior ranges `<= 0` are dropped before the mean. If none remain, or the window has fewer than 2 bars, the function returns `1.0`. | `CandleState.range_expansion_ratio` (`encoder.py:61`) is current range divided by the mean prior range over the lookback. Zero-range priors stay in that mean. An undefined ratio stays undefined, so it is distinct from a true ratio of 1. The packet's module docstring does not define this ratio (documentation gap on that docstring); the field line is the formula in the same module. | `lookback=5`. Five prior bars with `high == low`, current range `10`. Code returns `1.0`. Mean prior range is `0`. Mixed case: prior ranges `[0,0,0,0,10]`, current `10` → code returns `1.0`; mean of the five priors is `2`, ratio `5`. | Med | 78 | Average every prior range in the lookback slice. Return NaN when the mean is `<= 0` or the slice has no prior bar. |

Need to see: none.

Execution: UNVERIFIED (no code was run).

## PACKET B-0141

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/candle_state/encoder.py:190-191` | `atr_ratio` numerator is `high - low`. Denominator is `research.indicators.atr`, whose true range is `max(high-low, abs(high-prev_close), abs(low-prev_close))` (`indicators.py:25-27`). | Vol is current true range / trailing ATR (`encoder.py:12` and `encoder.py:60`). The numerator uses the same true range as `atr`. | 15 calm bars `O=100,H=101,L=100,C=100`, then `O=110,H=110.5,L=110.2,C=110.4`, `atr_period=14`. Hand trace: 13 true ranges of 1 plus current true range 10.5, ATR `23.5/14 ≈ 1.679`. Code ratio `0.3/1.679 ≈ 0.18` → `COMPRESSION`. True-range ratio `10.5/1.679 ≈ 6.25` → `EXPANSION`. | High | 95 | Set `cur_tr` with the same three-term true range as `atr`, using the previous bar's close when the window has two or more bars. |
| 2 | `src/research/candle_state/encoder.py:118-119` | `atr_ratio <= 0` returns `VOL_NORMAL` before the compression cut. | Constructor contract (`encoder.py:80`): `tr/atr <= compression_atr_ratio` (default 0.7) is `COMPRESSION`. A measured ratio of 0 is inside that cut. | 20 calm bars as above, then `O=H=L=C=100`. ATR stays positive (`13/14`). Ratio is 0. Code returns `NORMAL`. The cut says `COMPRESSION`. The same branch also labels a 1-bar window `NORMAL` because `atr` returns 0 and line 191 stores ratio 0. | High | 90 | Delete the `<= 0` return. Let ratio 0 fall through to `COMPRESSION`. Use a separate missing value when ATR is unavailable, and keep that path off the compression cut. |
| 3 | `src/research/candle_state/encoder.py:138-140` and `:151`; `src/research/indicators.py:33` | `sma_period <= 0` skips the short-window flat return (`len < 0` is false) and `window[-period:]` with period 0 is the whole window (`[-0:]` is `[0:]`). `volume_window <= 0` does the same in `_volume_z`. | A non-positive window takes the same result already used for too little history: trend `FLAT`, volume z `0.0`. | `CandleStateEncoder(sma_period=0)` on three rising closes `100,101,102`. SMA becomes their mean `101`, deviation `102/101 - 1 > 0.001`, trend `UP`. | Low | 92 | Reject non-positive `sma_period`, `volume_window`, `atr_period`, and `lookback` in `__init__`. |

Need to see: none. `_geometry` is a `@staticmethod` (`encoder.py:96`). `Candle.is_bullish` is `close > open` (`crt_engine_v2.py:148-149`); a zero body is already `DOJI` via `doji_body_pct`.

Execution: UNVERIFIED (no code was run).

High-issue tests (written to fail on the current source; not executed):

```python
def test_gap_bar_vol_uses_true_range():
    enc = CandleStateEncoder(atr_period=14, compression_atr_ratio=0.7, expansion_atr_ratio=1.5)
    calm = [_c(i, 100.0, 101.0, 100.0, 100.0) for i in range(15)]
    gap = _c(15, 110.0, 110.5, 110.2, 110.4)
    assert enc.encode(calm + [gap]).vol == VOL_EXPANSION


def test_zero_range_bar_vol_is_compression():
    enc = CandleStateEncoder(atr_period=14, compression_atr_ratio=0.7, expansion_atr_ratio=1.5)
    base = [_c(i, 100.0, 101.0, 100.0, 100.0) for i in range(20)]
    flat = _c(20, 100.0, 100.0, 100.0, 100.0)
    assert enc.encode(base + [flat]).vol == VOL_COMPRESSION
```

## PACKET B-0142

no findings

`permutation_p` builds a 0/1 target with the same validity mask the Stage-1 labelers emit (`transition_target.py:9-10`, target in `{0,1}`). `permutation_pvalue` is the documented add-one label shuffle: cell ids stay fixed, `ups` is permuted, IG is `H(direction) - H(direction|cell)`. Empty input and `n_permutations <= 0` return `1.0`. `seed_for` (`conditional_entropy_grid.py:185-186`) is the `sha256` the call graph left unresolved; it only seeds the draw.

Need to see: none.

Execution: UNVERIFIED (no code was run).

## PACKET B-0143

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/conditional_entropy_grid.py:181` consumed by `info_robustness.py:36` and `:57-62` | `partition_stat` rounds IG to 6 decimal places, and `information_gain` / `mi_stability` run the retention gate on that rounded value. `MI_RETENTION_MIN` is `0.50` (`info_robustness.py:25`), which matches the 50% rule. | Retention is `IG_test / IG_train` on the unrounded gains. Rounding belongs on the displayed fields only. | Raw train IG `0.0000014` rounds to `0.000001`. Raw test IG `0.0000006` rounds to `0.000001`. Retention becomes `1.0` and `passed` is true. Unrounded retention is `0.43`, below `0.50`. | Low | 80 | Have `information_gain` recompute `h_unconditional - h_conditional` from full-precision entropies, and apply `round(..., 6)` only in the returned display dict. |

`cross-check`: `_conditional_entropy_bits` (`process_diagnostics.py:176-191`) is weighted binary entropy in bits, and the 0/1 tests in `test_conditional_entropy_grid.py` match it (coin-flip IG 0, perfect IG 1). Year split 2024/2025 is the caller's mask (`transition_information.py:90-92`), which matches the function taking a train sample and a test sample.

Need to see: none.

Execution: UNVERIFIED (no code was run).

## PACKET B-0144

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/candle_state/info_robustness.py:77-81` | The scan sets `half` while `IG(h) >= 0.5 * IG(h0)` and `break`s at the first horizon that falls below. A later horizon is ignored. `h0` is the smallest key, which is horizon 1 when the caller passes `HORIZONS = [1, 2, 4, 8]`. `HALF_LIFE_MIN_BARS` is 4. | The function docstring defines half-life as the largest `h` with `IG(h) >= 0.5 * IG(h0)`. The module rule is that IG at a horizon `>= 4` is still at least half of the horizon-1 value. `cross_market` matches its rule (`info_robustness.py:89-95`): both pass → `UNIVERSAL`, crypto only → `DOMAIN_SPECIFIC`, every other pair → `REJECTED`. | `info_half_life({1: 1.0, 2: 0.4, 4: 0.9, 8: 0.9})`. At `h=2` the loop breaks, `half_life_bars` is 1, `passed` is false. Largest `h` with `IG >= 0.5` is 8, and at `h=4` the value `0.9` is still above half, so `passed` is true. | Med | 80 | Set `half` to the maximum `h` whose IG meets `0.5 * base`, with no `break`. Pass when that `h >= min_bars` and the base horizon is present and positive. |

Need to see: none.

Execution: UNVERIFIED (no code was run).

STATUS: DONE
checked: 2026-10-24
