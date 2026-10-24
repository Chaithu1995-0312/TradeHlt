I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet covers six flows. I'll read the cited functions and the callers they depend on, and I won't run anything.The packet’s pasted functions don’t match the current file. I’ll review the source at those line numbers.Review is file-read only. Nothing was executed. Packet excerpts were checked against the current source; findings cite the current lines. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`.

## PACKET C-0030

no findings

`recompute` (`metrics_oracle.py:179-211`) delegates to the functions under review. Those match the module contract at `metrics_oracle.py:15-21` and the production formulas: `CapitalCurve.max_drawdown_pct` (`backtest_v2.py:780-788`, fraction, `peak > 0` guard), profit-factor sentinel `999.0` when `gross_loss >= 0` (`backtest_v2.py:1882-1887`), and `_max_dd_rr` (`backtest_v2.py:1993-1999`). `expectancy_classical` equals `expectancy_mean` for every finite R, including zeros. `total_return_pct` is a fraction, which is what `cagr` (`:111-116`) requires for `(1+ret)`.

Need to see: none. A NaN in `rr` is dropped by both `r > 0` and `r <= 0`, so `profit_factor` can return `999.0` and `expectancy_classical` can disagree with `expectancy_mean`. The ledger contract is finite `pnl_rr_net`. That case is unspecified, not a defect against the written mirror.

No High issues.

## PACKET C-0031

no findings

`symbol_attribution` (`metrics_oracle.py:302-313`) applies `expectancy_mean`, `profit_factor`, and `win_rate` per symbol, which is what its docstring states. An empty list follows those functions (`0.0` trades / expectancy / PF / win rate). An all-win list returns the PF sentinel `999.0` because `profit_factor` does.

Need to see: none. The omitted root helpers were read. `top_n_contribution` (`:257-261`) matches `_top_n_contribution_pct` (`backtest_v2.py:1799-1805`), including the negative-`n` slice. `capture_ratio`, `giveback`, `time_efficiency`, `adverse_efficiency`, `largest_winner`, and `largest_loser` match their docstrings.

No High issues.

## PACKET C-0032

F-039, F-061, and F-108 are not in this packet. `_empty_metrics` is a `@staticmethod` (`performance.py:91-92`); `self._empty_metrics()` on an empty list does not raise. The packet excerpt omitted the decorator.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/analytics/performance.py:41-51` | Only `result == "WIN"` and `result == "LOSS"` enter the win and loss lists. `win_rate` uses `len(trades)`. Expectancy is `WR * avg_win - (1-WR) * avg_loss`, so every other row is charged a full average loss. `journal/schema.py:33` allows `BREAKEVEN` and `""`. | A non-WIN row contributes its own `pnl`. A `BREAKEVEN` at `0` does not change the mean. Any other `result` is rejected. | `[{"result":"WIN","pnl":100.0},{"result":"LOSS","pnl":-100.0},{"result":"BREAKEVEN","pnl":0.0}]`. Mean pnl is `0`. `compute` returns expectancy `-33.33`. Not executed. | Med | 86 | Sum `pnl` over all rows and divide by `len(trades)`, or reject a `result` outside `WIN`/`LOSS`. |
| 2 | `src/analytics/performance.py:50-51` | Profit factor divides by `abs(sum of LOSS pnl)` whenever the LOSS list is non-empty. A LOSS list whose pnl sums to `0` raises `ZeroDivisionError`. No LOSS rows return `inf`. | A zero loss-sum is a defined value, the same idea as the no-LOSS branch (`inf` or `0.0`), not an exception. | `[{"result":"WIN","pnl":50.0},{"result":"LOSS","pnl":0.0}]`. `compute` raises. Not executed. | Med | 97 | Guard the denominator. If it is `0`, return `inf` when gross win is positive and `0.0` when it is not. |
| 3 | `src/analytics/performance.py:78-89` | Drawdown is `(peak - running) / abs(peak)` only while `peak > 0`. A path that never goes above `0` keeps `max_drawdown` at `0.0`. The other fields are currency pnl. | A strictly losing path reports a positive drawdown in the same unit as `total_pnl`, or the field is named and documented as a ratio whose zero-peak case is undefined. | `[{"result":"LOSS","pnl":-100.0},{"result":"LOSS","pnl":-50.0}]`. `total_pnl` is `-150` and `max_drawdown` is `0.0`. Not executed. | Low | 74 | Track `peak - running` in currency from a starting equity of `0`, or document the ratio. |

Need to see: none. No in-repo caller constructs `PerformanceAnalyzer` outside `tests/test_analytics.py`, and those tests pass only `WIN`/`LOSS`. `by_regime` (`:67-70`) and `by_config` (`:72-75`) only regroup and call `compute`.

No High issues.

## PACKET C-0033

F-039, F-061, and F-108 are already recorded and are not restated. The continuation branch is present (`sl_tp_comparator.py:117-118`). The packet’s hardcoded `0.3/0.7/5/0.6/1.5` and `.get` defaults are not in the file. `derive_intent_from_features` (`:87-119`) reads `INTENT_CFG_KEYS` strictly.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/analytics/sl_tp_comparator.py:191-209` | On each bar, a TP2 touch exits the whole trade at TP2 before SL and before TP1. `realized_rr` is the full TP2 distance over risk. The docstring (`:175-176`) says this matches `BacktestRunner`. The governing engine path is intrabar and SL-before-target (`crt_engine_v2.py:3328-3349`): an OPEN trade that touches SL returns the stop; a bar that touches TP2 while OPEN still feeds TP1, and `update_trade` (`:2838-2884`) books a 50% partial and leaves the runner open. | Same-bar SL and target resolve SL-first, and a TP2 touch on an OPEN trade books the partial plus the runner instead of the full TP2 distance. | LONG entry `100`, SL `90`, TP1 `110`, TP2 `120`, one bar `high=120`, `low=90`. `simulate_exit` returns `TP2` and `realized_rr=2.0`. The engine trigger returns the SL price and a full stop at `-1R`. Not executed. | High | 94 | Walk with the engine order: SL before TP1 while OPEN, partial at TP1, runner to TP2 or the trailed stop. Do not take TP2 from the raw high when SL is also inside the bar. |
| 2 | `src/analytics/sl_tp_comparator.py:250-262` | `tp2_rate` / `tp1_rate` / `sl_rate` / `timeout_rate` count only the exact strings `TP2`, `TP1`, `SL`, and `TIMEOUT`. Any other `exit_reason` is in the denominator and in none of the rates. `compare` passes the ledger reason through (`:385`). `_resolve_exit` writes `TP1_TP2`, `TP1_BE_STOP`, `STOPPED_STRUCTURAL`, `TP1_TIMEOUT`, `UNCONFIRMED` (`backtest_v2.py:1731-1787`). | Those engine closes land in the matching rate. The four rates sum to `1` for every ledger reason the comparator claims to aggregate. | `[{"realized_rr": 1.5, "candles_held": 4, "exit_reason": "TP1_TP2", "sl_dist_atr": 1.0}]`. `tp2_rate` is `0.0`. Not executed. | Med | 95 | Map `TP1_TP2` to TP2, `TP1_BE_STOP` and `STOPPED_STRUCTURAL` to SL, and `TP1_TIMEOUT` / `UNCONFIRMED` to TIMEOUT before the counts. |
| 3 | `src/analytics/sl_tp_comparator.py:106-107` | LIQ_SWEEP is `sweep_detected or double_sweep` only. `ExecutionPlannerV1_2._derive_intent` (`execution_planner.py:419-425`) also has `e01_direction_aligned`: signed `liquidity_sweep` must match direction, and `double_sweep` alone does not qualify. The docstring (`:90-93`) says the two classifiers match exactly. `run_comparison_from_backtest` copies `INTENT_CFG_KEYS` and does not copy `liq_sweep_semantics`. On `v2_htfcrt_2026_08` that key is `legacy_unsigned` (`v2_htfcrt_2026_08.json:437`), so the armed path matches the unsigned branch. | The comparator follows the same semantics key. Under `e01_direction_aligned`, a direction-aligned sweep event is `LIQ_SWEEP` and an unsigned `double_sweep` with no event is not. | `sweep_detected=False`, `double_sweep=False`, `liquidity_sweep=-1`, direction `1`, with the e01 key. The planner returns `LIQ_SWEEP`. This function falls through. Not executed. | Med | 88 | Read `liq_sweep_semantics` and apply the same signed test as `_derive_intent`. |
| 4 | `src/analytics/sl_tp_comparator.py:476-482` | When CRT wins the primary metric, the recommendation always says `CRT SL is tighter`, then prints both `avg_sl_dist_atr` values. It does not compare them. The phrase mixes `R` and `ATR`. | The sentence states which side is tighter only after comparing the two averages, and it names one unit. | CRT expectancy `0.40`, legacy `0.10`, CRT `avg_sl_dist_atr` `3.0`, legacy `1.0`. The text says CRT is tighter (`3.00R` vs `1.00R`). Not executed. | Med | 96 | Compare the two averages. Say wider, tighter, or equal from that comparison. |
| 5 | `src/analytics/sl_tp_comparator.py:464-488` | A larger primary-metric value wins. A missing key becomes `0.0` on both sides, and a gap below `winner_epsilon` (`0.0001` on the active file) is a tie that says keep CRT. `max_drawdown_r` and `sl_rate` are lower-better. `_cli` passes `--metric` straight through (`:685-686`). | Higher-better and lower-better metrics are declared. An unknown name raises. A drawdown metric treats the smaller value as the winner. | `primary_metric="max_drawdown_r"`, CRT `2.0`, legacy `0.5`. The function returns `("crt", 1.5, ...)`. Not executed. | Med | 90 | Whitelist the metric and its direction. Raise on a name that is not in the aggregate. |
| 6 | `src/analytics/sl_tp_comparator.py:202-208` | `risk_dist == 0` stores `realized_rr` `2.0` on TP2, `-1.0` on SL, and `1.0` on TP1. Those values enter `expectancy_rr`. R versus a zero stop is undefined. | A zero risk distance does not invent an R. The row is excluded or marked invalid. | Entry `100`, SL `100`, one bar `high=110`, `low=100`, `close=100`, TP2 `110`. Result is `TP2` with `realized_rr=2.0`. Not executed. | Low | 93 | Return a non-numeric R or skip the row when `risk_dist == 0`. |

Need to see: none for the rows above. Whether a trade can exit on its entry bar is unverified; `compare` starts the legacy walk at `candle_open + 1` (`:406`). That slice was not judged a defect.

```python
def test_simulate_exit_same_bar_stop_beats_tp2():
    from analytics.sl_tp_comparator import simulate_exit
    out = simulate_exit(
        100.0, 1, 90.0, 110.0, 120.0,
        [{"high": 120.0, "low": 90.0, "close": 100.0}],
    )
    assert out["exit_reason"] == "SL"
    assert out["realized_rr"] == -1.0
```

This fails on current code (`exit_reason` is `TP2`, `realized_rr` is `2.0`). Not executed.

## PACKET C-0034

F-039, F-061, and F-108 are already recorded and are not restated. `print_summary` does not call `from_prod_config`. The unresolved `cls` edge is not in this function.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/analytics/sl_tp_comparator.py:296-304` | The table delta is CRT minus Legacy and can be negative. The WINNER line prints `winner_delta`. `_determine_winner` (`:485`) returns `abs(delta)` for a legacy win, so that line is the winner’s advantage and is positive. The label is `delta_{primary_metric}` for both. | One delta definition is printed in both places, or the WINNER line names itself as the winner’s margin. | CRT expectancy `0.10`, legacy `0.50`, winner `legacy`, `winner_delta` `0.40`. The table shows `-0.4000` and the WINNER line shows `+0.4000`. Not executed. | Low | 92 | Print CRT−Legacy on the WINNER line as well, or label it `winner margin`. |

Need to see: none.

No High issues.

## PACKET C-0035

F-039, F-061, and F-108 are already recorded and are not restated. `pip_size` from `sl_tp_comparison` is `0.0001` on the active file (`v2_htfcrt_2026_08.json:454`). `pnl_rr_net` divides price move and risk by the same `pip_size` (`backtest_v2.py:1426-1428`), so that constant cancels in R. It is not filed. `position_size` does not multiply by `pip_size` (`backtest_v2.py:737-755`).

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/analytics/sl_tp_comparator.py:137-147` and `:381-388` | Canonical `atr` is `atr_14_raw / close` (`feature_pipeline.py:992-995`). `compute_legacy_levels` adds `legacy_sl_atr_mult * atr` to price. `compare` divides a real price stop by that same `atr`. The planner converts with `atr * close` before a price offset (`execution_planner.py:462-466`). | Legacy SL/TP use absolute ATR (`atr * close`) as the price distance. `sl_dist_atr` divides a price distance by that same absolute ATR, on both arms. | Close `2650`, `atr=10/2650`, `legacy_sl_atr_mult=1`, direction `1`, entry `2650`. The stop is `2649.996226`. A 1 ATR stop is `2640`. Not executed. | High | 93 | `atr_abs = atr * close` when `close > 0`, and use `atr_abs` for the level offsets and both `sl_dist_atr` ratios. |
| 2 | `src/analytics/sl_tp_comparator.py:383-410` | CRT R is `pnl_rr_net` (costs and the partial blend already in the ledger). Legacy R is `simulate_exit`, which books the full raw target and no spread or slippage. The module header (`sl_tp_comparator.py:10-14`) says only SL/TP placement differs. | Both arms use one exit accounting. A legacy TP2 is the same partial blend and cost basis as the CRT ledger, or CRT is re-walked with the same raw walker. | Entry `100`, SL `90`, TP1 `110`, TP2 `120`, `pnl_rr_net=0.5`, one forward bar `high=120`, `low=100`, `close=115`, and absolute `atr` large enough that legacy TP2 is `120`. CRT `realized_rr` is `0.5`. Legacy `realized_rr` is `2.0`. Not executed. | High | 91 | Re-simulate CRT with the same walker, or run the legacy arm through the engine partial and the same cost model. |
| 3 | `src/analytics/sl_tp_comparator.py:386` and `backtest_v2.py:1493,1508` | Hold time is `candle_close - candle_open`. The trades CSV writes `duration_candles` and `candle_idx` (the open index) and does not write `candle_close`. The loader maps `candle_idx` to `candle_open` (`sl_tp_comparator.py:575`) and leaves `candle_close` missing, so the default is `0`. | CRT `candles_held` is `duration_candles` from the CSV, or `candle_close` is written and read. | A row with `candle_idx=5000` and `duration_candles=6`. `compare` stores `candles_held=0`. Not executed. | Med | 96 | Map `duration_candles` to `candles_held`, or emit `candle_close` and use it. |
| 4 | `src/analytics/sl_tp_comparator.py:641-650` | The newest `{instrument}_trades.csv` under `results/sl_tp_comparison_tmp` is loaded. `_write_trades` returns without writing when there are no rows (`backtest_v2.py:2225-2227`). An older file for that instrument stays the newest match. | A run that writes no trades compares an empty set. A new file is chosen only if this run created it. | A prior `XAUUSD_trades.csv` is in the temp tree. The new run closes no trades. The comparator loads the old file. Not executed. | Med | 90 | Delete the instrument’s old CSVs before `runner.run`, or compare only a path returned by this run. |
| 5 | `src/analytics/sl_tp_comparator.py:384` and `:378` | `pnl_rr_net or pnl_rr_raw` runs before `float`. A float net of `0.0` is falsy, so a dataclass record substitutes `pnl_rr_raw`. CSV strings such as `"0.0"` are truthy, so the CLI path does not take this branch. The same pattern is on `entry_price_fill`. | An explicit `0.0` net stays `0.0`. Raw is used only when net is absent. | `{"pnl_rr_net": 0.0, "pnl_rr_raw": 0.4, ...}` via `asdict`. CRT `realized_rr` becomes `0.4`. Not executed. | Med | 95 | If `"pnl_rr_net" in tr`, float that value, including `0.0`. Else use raw. |
| 6 | `src/analytics/sl_tp_comparator.py:592-593` | The loader rewrites only `STOPPED` to `SL` and `RESET_CLOSE` to `TIMEOUT`. `TP1_TP2`, `TP1_BE_STOP`, `STOPPED_STRUCTURAL`, `TP1_TIMEOUT`, and `UNCONFIRMED` pass through. `_aggregate_variant_results` then counts none of them (`:259-262`). | The remap covers every reason `_resolve_exit` can write, using the same buckets as the rate table. | CSV `exit_reason=TP1_TP2`. After load and `compare`, CRT `tp2_rate` is `0`. Not executed. | Med | 95 | Extend the map: `TP1_TP2` to `TP2`, stop-class reasons to `SL`, timeout and unconfirmed to `TIMEOUT`. |

Need to see: none for the rows above. `CandleLoader.stream` and `load_candles_from_csv` both parse `corpus_store.load(..., sequence_check=False)`. Whether a mid-file blank shifts `candle_open` against that list was not executed. `CandleLoader.count` (`backtest_v2.py:1171-1172`) counts text lines rather than yielded candles. `run_comparison_from_backtest` passes that count into `runner.run` and does not use it in `compare`.

```python
def test_legacy_stop_uses_absolute_atr():
    from analytics.sl_tp_comparator import compute_legacy_levels
    close = 2650.0
    atr_rel = 10.0 / close
    cfg = {
        "legacy_sl_atr_mult": 1.0,
        "legacy_tp_atr_mult_breakout": 2.0,
        "legacy_tp2_multiple": 2.0,
        "pullback_retest_depth_min": 0.3,
        "pullback_retest_depth_max": 0.7,
        "pullback_max_candles_since_sweep": 5,
        "breakout_body_ratio_min": 0.6,
        "breakout_disp_threshold": 1.5,
    }
    features = {
        "close": close, "atr": atr_rel,
        "sweep_detected": 0.0, "double_sweep": 0.0,
        "retest_depth": 0.0, "candles_since_sweep": 99,
        "momentum_score": 0.0, "body_ratio": 0.0, "disp_strength": 0.0,
        "ema_fast": close, "ema_slow": close,
    }
    levels = compute_legacy_levels(close, 1, features, cfg)
    assert levels["sl"] == close - 10.0
```

This fails on current code (`sl` is `2649.996226`). Not executed.

```python
def test_same_levels_do_not_compare_net_ledger_to_raw_full_tp2():
    from analytics.sl_tp_comparator import SLTPComparator
    cfg = {
        "max_candles_per_trade": 5,
        "primary_metric": "expectancy_rr",
        "winner_epsilon": 1e-4,
        "legacy_sl_atr_mult": 1.0,
        "legacy_tp_atr_mult_breakout": 2.0,
        "legacy_tp2_multiple": 2.0,
        "pullback_retest_depth_min": 0.3,
        "pullback_retest_depth_max": 0.7,
        "pullback_max_candles_since_sweep": 5,
        "breakout_body_ratio_min": 0.6,
        "breakout_disp_threshold": 1.5,
    }
    features = {
        "close": 100.0, "atr": 10.0,
        "sweep_detected": 0.0, "double_sweep": 0.0,
        "retest_depth": 0.0, "candles_since_sweep": 99,
        "momentum_score": 0.0, "body_ratio": 0.9, "disp_strength": 2.0,
        "ema_fast": 100.0, "ema_slow": 100.0,
    }
    rec = {
        "entry_price_fill": 100.0, "direction": "LONG", "features": features,
        "pnl_rr_net": 0.5, "pnl_rr_raw": 0.5, "exit_reason": "TP2",
        "candle_open": 0, "candle_close": 1,
        "sl_price": 90.0, "tp1_price": 110.0, "tp2_price": 120.0,
    }
    candles = [
        {"high": 100.0, "low": 100.0, "close": 100.0},
        {"high": 120.0, "low": 100.0, "close": 115.0},
    ]
    report = SLTPComparator(cfg).compare([rec], candles)
    assert report.per_trade[0]["legacy"]["realized_rr"] == report.per_trade[0]["crt"]["realized_rr"]
```

This fails on current code (legacy `realized_rr` is `2.0`, CRT is `0.5`) when the legacy ATR distance reaches TP2 `120`. Not executed. If `atr` stays the relative slot, the level bug hides this one; the test passes an absolute `atr` of `10` so the accounting gap is the failure.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
