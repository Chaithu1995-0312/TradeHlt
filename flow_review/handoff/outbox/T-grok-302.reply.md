I'll read the handoff and follow it with file reads and search only — no edits and no commands.The batch has six packets. I'll read the omitted callees and the pre-registration lines those packets depend on.Reply file not written (this session cannot edit or run). Findings are from the packet and from file reads. Pytest was not run.

## PACKET B-0145

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/candle_state/m5_incremental.py:128 | `incremental_p > alpha` is false when `incremental_p` is NaN, so `gate_a_pass=True` falls through to `VERDICT_PASS` | Program 9 Gate B passes only when the within-cell p is finite and `p <= 0.05`. A non-finite p is not that, and must not PASS | `stage1_verdict(True, float("nan"))` returns `"PASS"` | Low | 85 | Pass only if `math.isfinite(incremental_p) and incremental_p <= alpha`; otherwise return `VERDICT_M15_REDUNDANT` |

Need to see: none. `coarse_key` (`m5_incremental.py:52-55`) drops the first `|` component. `within_coarse_permutation_p` (`:75-119`) keeps an add-one right-tail p, fixes fine-cell totals, and shuffles the target by `(coarse id, random key)` onto the stable group order, so values stay inside each coarse cell. `_partition_entropy_from_ids` (`conditional_entropy_grid.py:217-229`) is the binary entropy of those weights. `scripts/research/m5_mtf_information.py:103-110` and `:183-191` pass aligned 0/1 targets and a finite p from this function, and fold half-life, MI retention, `n >= 30`, and `p_raw <= 0.05` into `gate_a` before `stage1_verdict`. The NaN path is not that caller. Equality at `alpha` stays PASS, matching pre-reg Gate B `p <= 0.05` and `tests/research/test_m5_incremental.py:100-101`. Not executed.

No High issue, so no failing pytest.

## PACKET B-0146

no findings

Need to see: none. Both constructors only store their arguments. Defaults in `encoder.py:75-83` are the fractions the encoder compares directly (`body_pct` against 0.6 and 0.1, `tr/atr` against 0.7 and 1.5, `|close/sma - 1|` against 0.001). `docs/research/preregistration-program-4bcd.md` does not list those encoder numbers, so "defaults equal the pre-registration" is UNVERIFIED. `rules=("H1","H4")` is a tuple. `calendar=None` is the UTC grid named in the constructor comment. No pytest was run.

## PACKET B-0147

no findings

Need to see: none. `_htf_state` (`mtf_conjunction.py:66-70`) resamples the prefix and encodes `htf[-htf_window:]`. `build` (`:72-92`) rejects an empty window, puts `base_label` plus each rule into `key`, and uses `_MISSING` (`"NA"`, `:26`) when a rule has no closed bucket. `resample` (`resample.py:157-171`) emits the previous bucket only when `bucket_floor` changes and does not flush the tail. `_bucket_start` (`:82-85`) floors H4 to 00/04/08/12/16/20. `_emit` (`:119-131`) uses first open, max high, min low, last close, and a `Decimal(str(volume))` sum. On disk, `bucket_floor` (`:107-109`) and `resample` (`:145-147`) also have a W1 branch the packet paste omits. This flow's rules are H1/H4/M15, so that branch is not on the path. Not re-reported: F-027, F-040. With an `fx_metals` calendar, `to_utc` (`clock_contract.py:186-188`) raises on an ambiguous wall label. That is the clock contract's fail-closed rule. Not filed. No pytest was run.

## PACKET B-0148

no findings

Need to see: none. `key_series` (`mtf_conjunction.py:95-140`) builds each base token from a tail of length `max(atr_period+1, sma_period, volume_window, lookback+1)`. `CandleState.token` (`encoder.py:63-66`) is only `direction/vol`, and `encode` (`:180-191`) takes ATR from the last `atr_period+1` bars, so that tail matches `build`'s full-prefix token. For each bar it takes the last HTF start strictly before `bucket_floor` of that bar, and the encode window `htf[max(0, j-htf_window+1):j+1]` is the same slice `build` passes as `htf[-htf_window:]` when the closed prefix matches. `tests/research/test_mtf_conjunction_m5.py:86-92` asserts that equality only at indexes 0, 37, 200, and 399. The full-series equality was not executed here. No pytest was run.

## PACKET B-0149

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/candle_state/reporting.py:35 | Any value that is neither `> 0` nor `< 0`, including NaN, takes the flat branch and breaks both streaks. `win_rate` (`:22`) still counts that value in the denominator as a non-win | The flat branch is for an exact `0.0` trade. A NaN net R is not a completed flat trade and should not reset a losing run or enter the win-rate denominator | `streak_metrics([-1.0, float("nan"), -1.0])` returns `max_losing_streak` 1. The two losses are one run if the NaN is not a trade | Low | 85 | Treat only `r == 0.0` as flat. Reject non-finite R before the counters |

Need to see: none. Wins are `net R > 0` (`:22`). A losing streak of 3 stays `max_losing_streak_ok` (`:42`). The rolling window (`:57-63`) is `n - window + 1` blocks of 10, and `all_windows_ok` is `worst >= 7`. Short samples return `n_windows` 0 and null flags (`:53-55`). `scripts/research/qualify_transitions.py:96-105` stores `report()` under `"reporting"` and takes the promote verdict from `finalize`, not from these flags. Empty input and the NaN path were not executed. No pytest was run.

No High issue, so no failing pytest.

## PACKET B-0150

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/candle_state/transition_target.py:50 | `np.any(fwd <= 0.0)` marks the bar invalid whenever any forward ATR is `<= 0`. A NaN does not trip `<= 0`, the mean is NaN, `NaN > theta` is false, and the bar stays valid with target 0 | Program 4/9: target is 1 iff `mean(ATR[t+1..t+k]) / ATR[t] > theta`, and valid only when that ratio is defined. A 0 ATR is a real value and stays in the mean. A NaN ATR is not a defined target | `vol_expansion_target([1.0, 0.0, 4.0], k=2, theta=1.5)` leaves `t=0` invalid with target 0. The ratio is `mean(0, 4)/1 = 2 > 1.5`, so valid should be true and target 1. `vol_expansion_target([1.0, nan, 1.0], k=2, theta=1.5)` leaves `t=0` valid with target 0 | Med | 88 | Drop the `fwd <= 0` test. If `ATR[t] > 0` and all `k` forward values are finite, set target from the mean ratio. Otherwise leave the bar invalid |

Need to see: none. `atr_per_bar` (`:30-31`) calls `indicators.atr` (`indicators.py:12-28`), which returns a short-window mean whenever the slice has at least 2 bars and returns 0 only when it cannot (`len < 2`). So `atrs[0]` is 0 and `atrs[1]` through `atrs[period-1]` are partial ATRs. That matches `atr`'s own fallback, so it is not filed against the "0 in warmup" wording. `range_expansion_target` (`:63-70`) keeps a 0 forward range inside the mean. `persistence_target` (`:84-89`) invalidates only the current label when it contains `=NA`, then requires `t+1..t+k` to equal it. `regime_transition_target` (`:103-107`) is valid only on `from_state` and looks for `to_state` on the next `k` bars. `m5_mtf_information.py:131-132` passes the vol axis split out of `direction/vol`, which matches the `COMPRESSION` / `EXPANSION` defaults. The two `vol_expansion_target` examples were not executed.

No High issue, so no failing pytest.

STATUS: DONE
checked: 2026-10-24
