I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet file is longer than one read. I'll finish it and check the callees the review depends on.## PACKET B-0300

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/oracle/exit_analysis.py:107-110` | `sliding_window_view(...).max/min` propagates NaN, so one NaN high/low makes that bar's MFE and MAE NaN. | Match `forward_walk.horizon_excursion` bar for bar. That walk only updates MFE/MAE when `fav > mfe` / `adv < mae`, and a NaN comparison does not update, so the other bars in the window still count. | `high=[1, nan, 3, 4]`, `low=high`, `entry=[1,1,1,1]`, `horizon=2`. Bar 0 window is indexes 1..2. Vector result is NaN. Scalar walk keeps fav=2 from the 3. Hand trace only; not executed. | Low | 78 | Use a NaN-skipping window max/min (`np.nanmax` / `nanmin`), and keep an all-NaN window as NaN. |
| 2 | `src/research/oracle/exit_analysis.py:138` | Divides by `risk_distance` with no sign check. Zero yields `inf`; a negative risk flips the R sign. `ComponentCostModel.cost_r` raises on `risk_distance <= 0`. | Return NaN, or raise, on non-positive risk so a zero-width stop cannot enter a mean as an infinite R. | `close=[100, 110]`, `entry=[100, 100]`, `risk_distance=[0, 1]`, `horizon=1`, `direction="long"` → `out[0]` is `inf`. Hand trace only; not executed. | Low | 90 | Where `risk_distance <= 0`, leave NaN (same as a missing window). |

Need to see:
- none. `cost_price` is a scalar price cost (`src/research/costs.py:261-296`); `entry` is unused there, so a single call broadcast across bars matches SEM-015 absolute price units. The window `i+1 .. i+horizon` matches `_sliding_max[i+1]`.

No High issue.

## PACKET B-0301

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/oracle/exit_analysis.py:208-210` and `:240` | `perfect = E[mfe_r] - min_cost` and `exit_axis_open` is `perfect > 0`. The ceilings caller (`scripts/research/exit_geometry_scan.py:182-188`) sets `mfe_r = price_mfe / this_cell_risk` and `min_cost = cost_price / (3.0 * atr)` via `min_achievable_cost`. Those are R units of two different stops. `reality_gap` still cancels `min_cost` and stays consistent; the level and the gate do not. | Subtract a cost expressed in the same risk as `mfe_r`. On a tight cell the lowest SEM-015 cost in that cell's R is `cost_price / this_cell_risk` (TP exit, zero nights). The widest-stop cost belongs on the widest-stop cell only. | Price MFE 0.20, cell risk 1, round-trip cost 0.30, widest risk 10. True ceiling in this cell's R is `0.20 - 0.30 = -0.10` (axis closed). Caller `min_cost` is `0.03`, so `perfect = 0.17` and `exit_axis_open` is True. Hand trace only; not executed. Corpus frequency UNVERIFIED. | High | 84 | Pass `min_cost` computed with each cell's own risk. Keep the grid-wide widest cost as a separate field on the widest cell. |
| 2 | `src/research/oracle/exit_analysis.py:206-210` | `_mean` drops non-finite values independently, then subtracts the two means. `n` counts finite `realised_gross_r` only. | Average `mfe_r` and `realised_gross_r` on the intersection of finite rows, so the gap is a per-trade difference on one population. | `mfe_r=[1.0, nan]`, `realised_gross_r=[nan, 0.0]`, `min_cost=0.1` → `perfect=0.9`, `exit_axis_open` True, with no row where both exist. Hand trace only; not executed. | Med | 86 | `ok = isfinite(mfe_r) & isfinite(realised_gross_r)`; mean both on `ok`. |
| 3 | `src/research/oracle/exit_analysis.py:252-265` | `EXIT_AXIS_CLOSED` whenever `exit_axis_open` is absent or false, including `blocks={}` and cells whose perfect bound is `None` (no finite MFE, or NaN `min_cost`). | Close the axis only when at least one cell has a finite perfect ceiling and none are `> 0`. Zero measured ceilings are an unmeasured gate, not a falsification. | `gate_verdict({})` → `verdict="EXIT_AXIS_CLOSED"`, `cells=0`, `perfect_ceiling_min=None`. Hand trace only; not executed. | Med | 90 | If no finite `perfect_information_upper_bound` exists, return a third verdict such as `EXIT_AXIS_UNMEASURED` and do not treat it as closed. |
| 4 | `src/research/oracle/exit_analysis.py:211` | `not perfect` skips utilization only for `None` and `0`. A negative perfect is truthy, so `structural / perfect` is stored (often a positive ratio). | Leave `ceiling_utilization` unset when the perfect ceiling is missing or `<= 0`. | `mfe_capture=0.01`, `min_cost=0.05`, `e_gross=-0.10` → `perfect=-0.04`, `util=2.5`. Hand trace only; not executed. | Low | 92 | Guard with `perfect is None or perfect <= 0`. |

Need to see:
- none. `_mean` / `_pctl` (`exit_analysis.py:178-185`) drop non-finite values and return `None` on an empty set. `CAPTURE_RATIO_MAX = 1.0 + 1e-6` (`:49`). Caller composition for finding 1 was read at `exit_geometry_scan.py:147-197`.

Pytest for the High issue (would fail on current code; not executed):

```python
def test_exit_axis_stays_closed_when_only_the_wide_stop_dilutes_cost():
    # Cell R uses risk=1. Wide-stop min_cost uses risk=10. Cost is 0.30 price.
    block = ceiling_block(
        mfe_r=np.array([0.20]),
        realised_gross_r=np.array([0.0]),
        min_cost=0.30 / 10.0,
        exit_object="SEM-017 two-target partial exit",
        cost_basis="SEM-015",
        tie_break="production",
    )
    assert block["exit_axis_open"] is False
    assert block["perfect_information_upper_bound"] < 0
```

## PACKET B-0302

no findings

`policy_for` returns `(None, 0.5)` for `production`, a fresh `NoModification()` for `fixed`, and `grid[name]` otherwise. `NoModification.name` is `"fixed"` (`src/research/oracle/stop_policy.py:53` and `:123`). `default_policy_grid` names do not collide. Unknown names raise `KeyError`. `sl_variants` and `build_bars` are the omitted trivial helpers; both match their names.

Need to see:
- none. `research.oracle.labeler.Bar` is not read by `policy_for`.

No High issue.

## PACKET B-0304

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/oracle/labeler.py:431-434` | The corpus identity check runs only when `bm_manifest.get("corpus_sha256")` is truthy. A missing or blank hash continues. `corpus_store.load` can also rewrite `corpus_path` onto a different admitted file (`src/data_ingestion/corpus_store.py:735-745`). | Refuse, exit 2, when `corpus_sha256` is absent or when the loaded SSOT sha differs. The comment directly above this check says the manifest is required to carry that hash. | Manifest `{"corpus_path": "data/mt5/XAUUSD_M15.csv", "instrument": "XAUUSD"}` with no `corpus_sha256`, and current bytes at that path differ from the matrix build (or SSOT rewrites the path). `main` returns 0 and writes `labels.csv`. Behavior of the branch is from the source read; a process run was not executed. | High | 90 | If `"corpus_sha256" not in bm_manifest` or the value is blank, print FATAL and return 2. Compare hashes whenever both sides exist. |
| 2 | `src/research/oracle/labeler.py:445-450` and `:520` | Cost discovery is hard-pinned to `results/research/xauusd_mt5_cost_calibration/*manifest_LATEST.json`. `sorted(...)[-1]` picks the lexicographic last name. `from_manifest(..., instrument=args.instrument)` does not check the manifest's instrument (`src/research/costs.py:186-249`). The written id is always `CM-XAUUSD-COMPONENT-MEASURED-V1`. | Charge the measured SEM-015 book for the instrument being labeled, and refuse a manifest that is not that instrument. With several LATEST files, pick by an explicit identity, not by sort order. | `--instrument EURUSD` with an EURUSD bar matrix still loads the XAUUSD calibration (`half_spread_usd`, `commission_per_oz_usd`) and records the XAUUSD id. Whether more than one LATEST file is on disk is UNVERIFIED: no tracked `*manifest_LATEST.json` was found by search. | Med | 82 | Fail if `args.instrument` is not the manifest instrument. Record `cost_model.provenance()` after `canonicalise`, and select one declared manifest path. |
| 3 | `src/research/oracle/labeler.py:405-408` | `lt_id.nunique() > 1` is the mix gate. pandas `nunique` defaults to `dropna=True`, so an all-null `lt_id` column has nunique 0 and passes. Rows are then stamped with null identity. | Refuse a join spine whose `lt_id` values are null or not a single id. | A matrix that has the `lt_id` column and every value null. `main` does not return 2. pandas default not re-executed here. | Med | 84 | `if matrix["lt_id"].isna().any() or matrix["lt_id"].nunique(dropna=False) != 1: return 2`. |
| 4 | `src/research/oracle/labeler.py:136-139` | An intent with no `tp1_atr_multiplier_<intent>` key silently uses `tp1_atr_multiplier`. | Use the per-intent production multiplier. An intent the CRT config does not declare should reject the unit, same as an inverted stop. | Matrix `trade_intent_long="UNKNOWN"` labels TP1 at the base R multiple and writes the row. | Low | 70 | Reject with `rejects["unknown_intent"]` when the intent key is absent. Whether the bar matrix emits such intents is UNVERIFIED. |
| 5 | `src/research/oracle/labeler.py:1-9` and `:429` | `main` always sets `sweep_lookback` from `backtest.htf_candles_per_range` (16 on `ACTIVE_VERSION` `v2_htfcrt_2026_08`). `label_corpus` then emits `sweep_extreme` as well as `disp_bar` and `fixed_atr`. | The module spec's product is `bars × {long, short} × {disp_bar, fixed_atr} × {production, optimistic}` (~378,000 on XAUUSD M15). The third geometry is described in the file as a robustness arm, so this is a spec/count gap on the command's actual product. | One labeled bar with `sweep_lookback=16` and both tie-breaks writes 12 units, not 8. | Low | 88 | State `sweep_extreme` in the module product line, or keep it off the default `main` path. |
| 6 | `src/research/oracle/labeler.py:337-345` then `:474` and `:535-536` | An empty `out_rows` builds a column-less frame. `_arm_summary` groups `sl_geom` / `tie_break` / `direction`, and the manifest sums `labels["gapped_stop"]`. | Write an empty label file and a manifest with zero counts. | Matrix whose every `_pos` fails `p + max_forward >= n_raw`. `main` raises `KeyError`. Hand trace only; not executed. | Low | 86 | If `labels.empty`, write the csv and a zeroed manifest and return 0 before column reductions. |

Checked and aligned: TP1/TP2 are R multiples of `risk_dist` (`crt_engine_v2.py:2730-2748`), the same formula as `label_corpus`. `duration_candles = i + 1` on `future` (`multi_tp_walk.py:333` and `:297`), and `exit_ts` at `p + duration` is that future bar. `calendar.wall().date()` is the market day because wall midnight is `day_start` (`market_calendar.py:7-14` and `:52-54`), which is 17:00 New York for fx/metals.

Need to see:
- none for the findings above. `AdverseFill` was not re-derived; `main` passes `stop_slippage` and `model_gaps=True` only.

Pytest for the High issue (would fail on current code; not executed):

```python
def test_labeler_refuses_matrix_manifest_without_corpus_sha256(tmp_path, monkeypatch):
    # Build bar_matrix.csv with lt_id/trace_id/bar_open_ts and one data row,
    # and manifest.json with corpus_path set and corpus_sha256 omitted.
    # Point corpus_store.load at a file whose sha256 is "abc".
    rc = main([
        "--instrument", "XAUUSD", "--timeframe", "M15",
        "--matrix-dir", str(matrix_dir), "--out-dir", str(tmp_path),
        "--limit-bars", "1",
    ])
    assert rc == 2
```

## PACKET B-0307

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/oracle/scan.py:424-428` | `shuffled_label.mean_R` is the mean of a permutation of the same values, so it equals `all_units.mean_R` for any finite sample. | The docstring requires a shuffle that can miss the base rate when the harness manufactures signal. A mean-invariant shuffle cannot show that. | Any `y_R_net` of two or more finite rows. `controls(...)["shuffled_label"]["mean_R"]` equals `controls(...)["all_units"]["mean_R"]`. Algebra; not executed. | Med | 96 | Shuffle a copy of the state columns, or of block ids, against a fixed `y`, and compare a cell's lift on the shuffled states to the real lift. Comparing two means of the same multiset cannot fail. |
| 2 | `src/research/oracle/scan.py:189-191`, `:220`, `:248-249`, `:271-272` | `l1_marginal` / `l2_state_cells` set `beats_base` from the pooled frame mean and `beats_zero` from `lo > 0`. `controls` reports `long_only` / `short_only` and no reviewed function attaches either hurdle to a cell. | A cell beats the direction-matched base rate and the `long_only` control. The module states that zero is not that hurdle. | A mixed long/short frame whose short cell has `lo` above the pooled mean and below the long-side mean is stored as `beats_base=True`. `long_only` is never consulted. | Med | 76 | Split `l1`/`l2` by `direction`, and set `beats_long_only` from `controls()["long_only"]` on the same blocks. |
| 3 | `src/research/oracle/scan.py:201-203` | `x >= nanpercentile(x, 90)` keeps every tie at the threshold, so a discrete feature's "top decile" can be most of the rows. | A top decile is about one tenth of the finite rows, with an explicit tie rule. | 1000 rows, 400 of them sharing the 90th-percentile value. `top` has about 400 rows. The mean is then a large-mass mean. Hand trace only; not executed. | Low | 80 | Take the top `ceil(0.1 * n)` rows by rank, and record the tie policy. |
| 4 | `src/research/oracle/scan.py:254-255` | `df.index.isin(group_labels)` selects every row that shares an index label with the group. | Select the rows that are in that group. | Index `[0, 0]`, state column `["A", "B"]`. Group `"A"` includes index label 0, and `isin` also selects the `"B"` row. | Low | 74 | Build the mask from the group's integer positions. Label frames from `label_corpus` use a unique RangeIndex; this fires after a concat that repeats labels. |
| 5 | `src/research/oracle/scan.py:63-64` and `:275` | `positions[cut_idx]` on an empty frame, and `sort_values("lift_R")` on an empty `l2` frame, raise. | Return an empty `Partition` / empty cell frame with the meta filled. | `partition(df_with_no_rows)` → `IndexError`. `l2_state_cells` with no state columns → `KeyError`. Hand trace only; not executed. | Low | 82 | If `n == 0`, return empty train and test. If `rows` is empty, return an empty frame with the expected columns. |

`partition`'s stride is every `horizon`-th sorted unique `_pos`. For strictly increasing integer positions the gap is at least `horizon`, so two test labels do not share a forward bar. Purge `test_start_pos - embargo_bars - horizon` matches a forward window of `i+1 .. i+horizon`. `rank_auc` midranks match the Mann-Whitney identity. `_blocks_of` is `_pos // horizon` (`scan.py:137-138`).

Need to see:
- none.

No High issue.

## PACKET B-0308

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/oracle/scan.py:507-515` | Builds `mapping` from a permutation of block ids, then `argsort`s every row by `mapping[block]` and writes `y` back in that order. Whole-block label runs survive only when every block has the same row count and rows are stored grouped by block. The tail block (`_pos // horizon`) is shorter whenever the span is not a multiple of `horizon`, and a rejected bar shortens another block. The spliced `y` is what `l3_conjunctions` bootstraps. | Move each block's label vector onto one other block, intact, including a short tail. The comment on these lines requires that within-block order stay intact. | `blocks` sizes 2, 1, 2 and `y=[10,11, 20, 30,31]`. One mapped order is `[2, 3,4, 0,1]`, so the first block's new labels are `[20, 30]`, taken from two source blocks. Hand trace only; not executed. | High | 88 | For each source block, copy its `y` slice onto the row positions of `mapping[block]`. Require equal within-block order. Refuse to argsort unequal lengths into the original positions. |
| 2 | `src/research/oracle/scan.py:302` and `:331-333` | `beats_base` compares the conjunction CI with the pooled frame mean. `beats_zero` compares with 0. There is no direction split and no `long_only` comparison. | The same module rule as B-0307: a cell beats the direction-matched base and `long_only`. | A conjunction whose lower CI clears a mixed-direction mean and loses to `long_only` is stored as `beats_base=True`. | Med | 76 | Score conjunctions inside one direction, and record `beats_long_only` from that direction's passive long book. |
| 3 | `src/research/oracle/scan.py:344` | `lname.split("=")[0]` is the family key. A state value that itself contains `=` still yields the column name as the first segment, so family exclusion stays intact. A column name that contained `=` would merge two families. | Treat the column name as the family, using a separator that cannot appear in names, or split on the first separator only after the column name is known. | No current `_REQUIRED_STATE_COLUMNS` name contains `=`. This is latent. | Low | 60 | Store `(family, cell, mask)` tuples and do not re-parse the display string. |

`state_columns` fail-closes on `crt_state_resolved` and on missing required columns. Required names do not use the `state__` prefix, so `extend` does not duplicate them.

Need to see:
- none. `_blocks_of` was read (`scan.py:137-138`).

Pytest for the High issue (would fail on current code; not executed):

```python
def test_block_permutation_keeps_each_block_label_run_intact():
    y = np.array([10.0, 11.0, 20.0, 30.0, 31.0])
    blocks = np.array([0, 0, 1, 2, 2])  # lengths 2, 1, 2
    uniq = np.unique(blocks)
    rng = np.random.default_rng(0)
    shuffled_blocks = rng.permutation(uniq)
    mapping = dict(zip(uniq.tolist(), shuffled_blocks.tolist()))
    order = np.argsort([mapping[b] for b in blocks], kind="stable")
    moved = y[order]
    # Current argsort splice: the two rows that land on block 0 are not
    # one original block's labels.
    runs = [tuple(y[blocks == b]) for b in uniq]
    head = tuple(moved[:2])
    assert head in runs
```

STATUS: DONE
checked: 2026-10-24
