I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet is six semantic reviews. I'll read the functions and the helpers those snippets depend on, and I won't run anything.## PACKET B-0165

no findings

Need to see:
- none. `join_families` calls `join_on_run_id` three times on the `run_id` field and leaves the bar fallback to `join_on_instrument_bar`, which matches its docstring and `docs/implementation_plan/cross-family-run-join.md` §2. `normalize_run_id` strips, then maps a key to its value, which matches the docstring order (key, then already-canonical, then unchanged). The canonical-value branch returns the same string as the final return. No Python was run.

No High issues.

## PACKET B-0166

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/cross_sectional.py:89-96 | Duplicate perp timestamps stay in the file. Funding keeps both rows, sorts stably, and `dict(zip(ftimes, frates))` plus `bisect_right - 1` use the later rate. Basis last-write wins in `bmap`. The close path raises `DatasetIntegrityError` on a duplicate timestamp (`backtest_v2.py:1146-1149`). | Reject a repeated funding or basis timestamp the same way the close loader rejects a repeated bar. | Two `{SYM}_FUNDING_8H.csv` rows at the same timestamp with rates `0.001` and `0.01`. Accrual and the forward-fill both use `0.01`. | Low | 80 | Raise `ValueError` when a parsed funding time or basis time is already present. |
| 2 | src/research/cross_sectional.py:172-180 | `build_panel` keeps `timestamps` in caller order and checks length only. `Panel` says those timestamps are sorted (`cross_sectional.py:56`). `load_panel` sorts (`:139`). Index `t+H` is then the hold only when that tuple is time-sorted. | Reject a timestamp sequence that is unsorted or contains duplicates before building the panel. | `timestamps = [2, 0, 1]` with three closes. A hold from index 0 to index 1 walks from time 2 to time 0. | Low | 74 | Require `ts == tuple(sorted(set(ts)))` and raise otherwise. |

Need to see:
- none. `CandleLoader.stream` already rejects duplicate and out-of-order close timestamps and NaN OHLC (`ohlcv_schema.py:299-303`), so the `c <= 0` check in `load_panel` is the non-positive-close gate on that path. F-039 is already recorded and is not re-reported. No Python was run.

No High issues.

## PACKET B-0167

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/cross_sectional.py:425-444 | The winning control is the max of every control, including `equal_weight_market` (`CONTROL_NAMES` at `:384`). Gate 4 requires `mean_net >` that max. A pass of gates 1–6 therefore already has `beats_market` true, and `_finalize` (`:473-475`) never assigns `REDUNDANT` on this path. Gate 6 also permutes against that same winner, so when the market basket is the highest control the permutation opponent is the market series. The pre-registration says `REDUNDANT` is a pass of gates 1–6 that still loses to the equal-weight market (`docs/research-readiness/program-5-cross-sectional-preregistration.md` §6 and §9.4). The same section’s gate 4 says the winner is the max of a set that includes that market. | Gate 4 and gate 6 should use the best non-market control. The market basket should decide only `beats_market` / `REDUNDANT`, which `_finalize` already applies before BH. | `mean_net = 0.05`, market mean `0.04`, next control mean `0.00`. The code’s winner is the market. A permutation against the market series can fail gate 6. Against the `0.00` control the same book can pass gates 4 and 6 and then be `REDUNDANT` or `PROMOTE` from the market check. `test_verdict_ladder` injects `beats_market=False` with empty reasons and does not go through `_evaluate`. | Med | 76 | Drop `equal_weight_market` from the argmax and from the permutation control. Leave it as `market_key`. |

Need to see:
- none. `net_series` matches the frozen cost line `gross - (sum |w|) * bps/1e4` (preregistration §7). `long_only_weights` and `random_ls_weights` match the §5 control definitions for the frozen `k=2`, `N=6` cohort (`2k <= N`). No Python was run.

No High issues.

## PACKET B-0168

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/cross_sectional.py:501 | `n_rebalances_total` is `len(panel)`, and `Panel.__len__` is `len(timestamps)` (`:62-63`). Each interpreter’s sample size is `len(grid)` from `rebalance_grid`, stored as `n` inside `_evaluate`. The manifest copies this field (`scripts/research/qualify_cross_sectional.py:120`). | Publish the bar count under a bar-count name. Rebalance counts stay on each interpreter, because `L` and `H` change the grid. | 100 bars, `L=10`, `H=10`. The grid is `t = 10,20,...,80` (8 points). The report field is `100`. | Med | 93 | Set the summary from `len(self.timestamps)` under `n_bars`, or delete the cohort-level rebalance total. |
| 2 | src/research/cross_sectional.py:286-290 | `H <= 0` makes `t + H < n` stay true and `t += H` stuck or moving backward, so `rebalance_grid` does not return. | Reject a non-positive hold before the loop. Frozen Program 5 holds are 8, 16, 32, and 96. | `rebalance_grid(8, 0, 100)` never returns. | Med | 90 | If `H < 1`, raise `ValueError`. |
| 3 | src/research/cross_sectional.py:211-214 | For `L < 0`, `start = max(L, warmup)` can be `0`, and momentum/reversal read `c[t - L]`, which is `c[t + abs(L)]`, a later bar. The module rule is that a score at `t` reads closes at or before `t`. Carry/basis/vol with `L < 0` get an empty slice and a zero score instead. | Reject `L < 1` before any score or grid is built. | `scores(panel, 0, "momentum", -5)` on a panel longer than 5 uses `c[5]` as the base of the score at bar 0. | Med | 84 | If `L < 1`, raise `ValueError` in `scores` and in `rebalance_grid`. |
| 4 | src/research/cross_sectional.py:242-245 | Top-k and bottom-k are applied with `+=`. When `2k > N` the overlap nets to 0, so that name is flat. The docstring states top-k long and bottom-k short. Frozen Program 5 is `k=2` of 6 names, where `2k < N` and the ranges are disjoint. | Require `2k <= N` and `k >= 1`, and keep the two sides disjoint. | Scores `A=3,B=2,C=1`, `k=2`. Weights are `A=0.5, B=0, C=-0.5`. | Low | 86 | Raise when `k < 1` or `2 * k > len(score)`. |
| 5 | src/research/cross_sectional.py:494 | BH receives `r["p_value"]`, which `_evaluate` stored with `round(p_value, 6)` (`:461`). Gate 6 compared the unrounded `p`. `benjamini_hochberg` keeps names with `p <= (i/m)*alpha` (`qualification.py:151-154`). | Run BH on the same unrounded `p` gate 6 used. Round only in the serialized report. | One passing name, raw `p=0.0100004`, `alpha=0.05`, cohort size 5. Rank-1 threshold is `0.01`. Rounded `0.010000` survives BH. The raw value is above `0.01`. | Low | 80 | Store the full `p` for gate 6 and BH. Round a display copy. |

Need to see:
- none. `sha256` in `_seed_for` (`:331-332`) is the unresolved call; it seeds `random.Random` from a stable digest. `scores` for momentum is the trailing L-bar return, and `vol` is minus the pstdev of the last L returns, matching preregistration §4. Ranking is unchanged by pstdev versus sample stdev because every name uses the same L. No Python was run.

No High issues.

## PACKET B-0169

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/cross_sectional.py:636 | Same field as B-0168: `n_rebalances_total` is the panel bar count. Harvest grids use `H` in `{96, 288, 672}` (`program-6b-carry-harvest-preregistration.md` §4), so the rebalance count is far smaller than `len(panel)`. | Same repair as B-0168. | 1000 bars, `L=1`, `H=96`. Grid length is 10 (`t = 1,97,...,865`). The field is `1000`. | Med | 93 | Report `n_bars` from `len(timestamps)`, and keep per-spec `n`. |
| 2 | src/research/cross_sectional.py:613-631 | Specs are stored by `spec.name`. `tradeable` / `diagnostic` are separate lists built from `include_price`. A repeated name keeps the later spec’s series in `pre`, and that name is then finalized into `interpreters` and into `diagnostics`. The docstring says funding-only results stay out of the promotion surface. | Reject duplicate spec names before the loop, and key the two surfaces so a name is in one of them. | `HarvestSpec("h", 1, 4, include_price=True)` followed by `HarvestSpec("h", 1, 4, include_price=False)`. `interpreters["h"]` is the funding-only series and can be `PROMOTE`. | Med | 78 | Raise on a repeated `spec.name`. The frozen 6b names are unique. |
| 3 | src/research/cross_sectional.py:615 | `qualify_harvest` calls `_evaluate` with `HARVEST_CONTROL_NAMES`, which includes `equal_weight_market` (`:517`). That is the same gate-4 winner rule as B-0167, so a 6b pass of gates 1–6 already beats the market basket. Program 6b §6 still defines `REDUNDANT` as a pass of gates 1–6 that loses to `equal_weight_market`. | Use the B-0167 repair. Keep `cash` inside the gate-4/6 set. The spec puts `cash` in the horse race (`program-6b` §5). | Same numbers as B-0167, with `cash` mean `0`. The winner is still the market when the market mean is highest, and the verdict is gate-4 `REJECT`. | Med | 76 | Exclude only `equal_weight_market` from the argmax. |

Need to see:
- none. `harvest_net_series` matches program 6b §2: funding sum over `(t, t+H]`, signed `-w * accrued`, price term `spot_ret + (premium[t+H] - premium[t])`, cost `sum(|w|) * bps/1e4`. The tests in `tests/research/test_harvest.py` encode that boundary; they were read, not executed. `_finalize_diagnostic` maps `expectancy > 0` to `DIAGNOSTIC_POSITIVE` and every other value to `DIAGNOSTIC_NEGATIVE`, which matches §3 (`E≤0`). No Python was run.

No High issues.

## PACKET B-0170

no findings

Need to see:
- none. `require_all` returns a present `max_rows` whose value is `None` (`strict_config.py:123-129`), and `from_dict` keeps that `None`. The emit path hard-codes `decision_weight` `0.0` (`shadow.py:156` and `:176`), which matches the module docstring. That emit path is outside `from_dict`. No Python was run.

No High issues.

STATUS: DONE
checked: 2026-10-26
