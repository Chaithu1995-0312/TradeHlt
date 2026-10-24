I'll read the handoff and follow it with file reads and search only. No edits and no commands.The batch has six review packets. I’ll read the cited source around each one and check only the behaviors the specs make load-bearing.## PACKET B-0133

No findings.

`_pos` stays on the frame through `finalize()` (`dropna` is restricted to canonical columns, then `build_feature_vector` uses that same frame), so `vectors[row_i]` and `pos[row_i]` are the same surviving bar. `DIRECTION_MAP` contains only the six declared directional names; `Compression`, `DoubleSweepTrap`, and a `MarketShape.name is None` bar (the UNNAMED case) all miss the map and are omitted. `feature_states.classify_vector` checks `len(CANONICAL_FEATURES)`, which is the width `FeaturePipeline.run` returns.

Need to see: none. `classify_vector` and `CandleLoader.stream` were read. Not executed this session.

## PACKET B-0134

No findings.

`Direction` values are `LONG`, `SHORT`, and `NONE` (`state_identity.py`). After `strip().lower()`, those three land on `long`, `short`, and `None`. The docstring's enum repr `Direction.LONG` / `Direction.SHORT` does the same because the tokens are substrings and `direction.short` does not contain `long`, `buy`, or `bull`.

Need to see: none. Not executed this session.

## PACKET B-0135

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/adapters/spine_signal_source.py:220-226` with `src/runtime/backtest_v2.py:2223-2227` | `ReportWriter._write_trades` returns `""` and writes no file when `journal.to_csv_rows()` is empty. The adapter then `rglob`s `{instrument}_trades.csv` under a reused `out_dir` (`exist_ok=True`) and parses the max-mtime file. A run that closed nothing still returns whatever older run left on disk. Equal mtimes keep filesystem order. | The entries are this run's committed trades. No new trades file means an empty dict. | Plant `out/BNBUSDT__v1/run_old/BNBUSDT_trades.csv` with one row. Run again so the journal closes zero trades. The second call returns that old row. | High | 90 | Parse the path `run()` just wrote. If `_write_trades` wrote nothing, return `{}`. Do not select by mtime. |
| 2 | `src/research/adapters/spine_signal_source.py:141-155` then `:204-211` | Glob failure falls through to `{instrument}_M15.csv` whenever that file exists. `spine.timeframe` is applied only after the path is chosen, so an H1/H4 declaration is then stamped onto M15 bars (`gap_reset_minutes = gap_bars * BAR_MINUTES[tf]`). | A declared non-M15 timeframe reads a file of that bar size. A missing file raises. | `pattern=*_H1.csv`, `timeframe=H1`, directory contains only `BNBUSDT_M15.csv`. Resolver returns the M15 file and the runner is told the bars are H1. | High | 85 | Pass `timeframe` into `_resolve_csv`. Delete the M15 fallback when `timeframe` is set and is not `M15`. |
| 3 | `src/research/adapters/spine_signal_source.py:245-261` | `KeyError` / `ValueError`, an unrecognized direction, or `risk<=0` / `reward<=0` skips the row. A missing `tp1`/`tp2` column skips every row. The function logs `len(out)` and returns that subset. | A schema miss fails closed. A skipped row is counted apart from a real empty book. | Header has `direction,candle_idx,entry_raw,sl` and no `tp2`, while `spine.tp_target` is `tp2`. Every data row hits `KeyError` and the result is `{}`. | Med | 85 | If the header lacks `direction`, `candle_idx`, `entry_raw`, `sl`, or `tp_col`, raise. Count skipped rows and raise when the file had data rows and `out` is empty. |
| 4 | `src/research/adapters/spine_signal_source.py:262-263` | Two rows with the same `candle_idx` share one dict key. The later row replaces the earlier one. | Each committed entry is exposed. Same-bar rows stay distinct or the collision raises. | Two closed rows both with `candle_idx=10`. The dict holds one `SpineEntry`. | Low | 70 | Key by `(research_index, trade_id)` or raise on a duplicate index. |

Index contract `research_index = candle_idx - 1` matches the writer: `CRTBarDriver.advance` increments `candle_idx` before the warmup return (`crt_bar_driver.py:332-353`), and `to_csv_rows` stores `candle_idx = candle_open` (`backtest_v2.py:1508`). `XAUUSD` is in `INSTRUMENT_PIP` at `0.01`.

Need to see:
- Whether `pip_size=0.0001` (the `.get` default; `BNBUSDT` and `SOLUSDT` are absent from `INSTRUMENT_PIP`) changes which bars reach `TRADE_OPENED`, or only pip PnL. Not traced into a reject.
- Whether `CandleLoader.count` (`splitlines()-1`, so a trailing blank is included) changes the trade set. The run loop iterates `stream()`, not `count()`.
- `overrides={"_spine_adapter": "1"}` has no reader under `backtest_v2.py`.

Not executed this session.

```python
def test_zero_close_run_does_not_reuse_older_trades_csv(tmp_path, monkeypatch):
    inst, version = "BNBUSDT", "v_test"
    old = tmp_path / f"{inst}__v_test" / "run_old"
    old.mkdir(parents=True)
    (old / f"{inst}_trades.csv").write_text(
        "direction,candle_idx,entry_raw,sl,tp1,tp2\nLONG,2,100,99,101,102\n",
        encoding="utf-8",
    )
    import runtime.backtest_v2 as bt
    monkeypatch.setattr(bt.BacktestRunner, "run", lambda *a, **k: None)
    src = ProductionSpineSource.__new__(ProductionSpineSource)
    src._out_root = tmp_path
    src._spine_block = lambda: {"scorer_mode": "calibrated", "tp_target": "tp2"}
    src._resolve_csv = lambda instrument: "unused.csv"
    monkeypatch.setattr(bt, "CandleLoader", lambda *a, **k: type("L", (), {"stream": lambda self: iter(()), "count": lambda self: 0})())
    got = src._compute_entries(inst, version)
    assert got == {}  # current code returns the planted LONG at research index 1
```

```python
def test_declared_h1_does_not_silently_open_m15(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "BNBUSDT_M15.csv").write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")
    src = ProductionSpineSource.__new__(ProductionSpineSource)
    src._cfg = lambda: {"universe": {"data_dir": str(data), "pattern": "*_H1.csv"}}
    # timeframe is H1 on the spine block; resolver must not hand back the M15 file
    path = src._resolve_csv("BNBUSDT")
    assert path.endswith("BNBUSDT_H1.csv")  # current code returns BNBUSDT_M15.csv
```

## PACKET B-0136

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/adapters/structural_event_source.py:73-77` and `:103-118` | A SWEEP is stored only in `pending_sweep` and appended on flush when `reached_retest` is still false. After RETEST, flush drops it. DISPLACEMENT and EXPANSION are appended immediately with `completed=False` and never rewritten (the dataclass is frozen). | Each event carries `completed` for whether that sweep's episode reached RETEST. The completed sweep→displacement→retest chain is in the list, and the sweep-only control is the incomplete SWEEP rows. | Transitions SWEEP, DISPLACEMENT, EXPANSION, RETEST, RANGE on matched timestamps. The list has DISPLACEMENT `completed=False`, EXPANSION `completed=False`, RETEST `completed=True`, and no SWEEP row. | High | 82 | Buffer the episode. On RANGE, the next SWEEP, or EOF, emit SWEEP plus the stage rows with one `completed` value. |
| 2 | `src/research/adapters/structural_event_source.py:94-99` | A STATE_TRANSITION whose normalized timestamp is absent from `ts_map` is `continue`d before `_flush`. A missed SWEEP leaves the previous `pending_sweep` open. A later matched RETEST sets `reached_retest` on that previous episode, and flush then drops it. | A new SWEEP closes the previous episode before any later RETEST can attach to it. An unmatched timestamp is counted and does not retarget the open episode. | Pending SWEEP at index 10. Next record is SWEEP with timestamp `""`. Then RETEST matches. Flush sees `reached_retest` and emits neither sweep. | High | 85 | On SWEEP, flush and reset before the timestamp lookup. If the new SWEEP's timestamp misses, leave `pending_sweep` empty. |
| 3 | `src/research/adapters/structural_event_source.py:39-41` | `_body_dir` returns `long` when `close >= open`. A doji is a long continuation (and a long "implied reversal" on the sweep-only row). | Body sign is long only when close is above open, and short only when close is below open. A zero body stays an explicit unsigned value the harvester can drop or record as unknown. | Displacement candle `open=close=100`. The DISPLACEMENT event is `direction="long"`. | Med | 85 | Return `None` when `close == open`, and do not append an event whose direction is unsigned. |
| 4 | `src/research/adapters/structural_event_source.py:51-57` with `backtest_v2.py:2246-2249` | Events are chosen by max mtime, then by a wider `parents[1]` search. `_write_events` writes nothing when the event list is empty, so an older `{instrument}_events.jsonl` is parsed as this run. | The file parsed is the one this `_run_backtest` call wrote. | `run_dir` has no new jsonl; a sibling run under `parents[1]` has a newer `XAUUSD_events.jsonl`. Harvest parses the sibling. | Med | 75 | Use the path returned by this call. Raise when it is missing. |

`atr()` on `candles[i-period:i+1]` is 14 true ranges for `period=14`. That matches the helper's simple mean. Sweep-only direction uses the sweep candle's body, which is what the module docstring states for control D.

Need to see: `iter_records` parquet-vs-jsonl freshness (`parquet_store.py`) was not read past the stub. Not executed this session.

```python
def test_completed_episode_keeps_sweep_and_marks_displacement():
    # After a matched SWEEP -> DISPLACEMENT -> RETEST -> RANGE:
    stages = {(e.stage, e.completed) for e in events}
    assert ("SWEEP", True) in stages
    assert ("DISPLACEMENT", True) in stages
    # current code: no SWEEP row, DISPLACEMENT.completed is False, only RETEST is True

def test_unmatched_sweep_does_not_swallow_the_previous_episode():
    # SWEEP at a matched bar, then SWEEP with timestamp "", then a matched RETEST, then RANGE.
    sweeps = [e for e in events if e.stage == "SWEEP"]
    assert len(sweeps) == 1 and sweeps[0].completed is False
    # current code emits no SWEEP: reached_retest is set on the old episode and flush drops it
```

## PACKET B-0137

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/band_validation.py:112` | Always returns `df["ema_spread"] / close`. `FeaturePipeline` loads `get_prod_section("feature_pipeline")` from `PROD_VERSION` (`production_config.py:61-69`, `:490-503`). `ACTIVE_VERSION` is `v2_htfcrt_2026_08`, and that file sets `normalization_basis` to `atr_absolute` (`v2_htfcrt_2026_08.json:1126`). Under that arm the column is already `(ema_fast-ema_slow)/(atr*close)` (`feature_pipeline.py:1074-1082`), i.e. FM-030. Dividing by `close` again yields FM-030/close (about 1/price on gold). | The returned series is dimensionless FM-030: `(ema_fast-ema_slow)/(atr*close)`. | `ema_fast-ema_slow=4`, close-relative `atr=0.001`, `close=2000`. Pipeline `ema_spread=2`. The function returns `2/2000=0.001`. | High | 88 | Use the column as-is when `normalization_basis==atr_absolute`. Divide by `close` only on the `atr_relative` arm, where `legacy/close` is FM-030. |
| 2 | `src/research/band_validation.py:121-122` | `p + horizon < n_raw` is the only horizon check. A negative horizon passes, and `raw_close[p + horizon]` uses Python negative indexing. | `horizon` is a positive forward bar count. `horizon <= 0` raises. | `horizon=-1`, `p=0`, ATR>0. `raw_close[-1]` is the last close in the frame, stored as the first bar's forward return. | Med | 90 | Require `horizon >= 1` before the loop. |
| 3 | `src/research/band_validation.py:60-61` | Uniqueness is `len(set(edges)) != len(edges)`. `NaN != NaN`, so duplicate NaN edges do not shrink the set. `list != sorted` does not reject a single NaN edge either. | Edges are finite and strictly increasing. NaN is rejected. | `edges=(float("nan"), float("nan"))`, `labels` length 3. `__post_init__` accepts them. Execution of this set check: UNVERIFIED. | Low | 70 | Reject when any edge is non-finite, then require `edges[i] < edges[i+1]`. |

`atr_abs = df["atr"] * close` matches the spec: the `atr` column is still close-relative (`feature_pipeline.py` assigns `close` nowhere). Forward drift uses `raw_close[p + horizon] - raw_close[p]`, and `p` is the carried `_bv_pos`.

Need to see: none further. The numeric row was not produced by a run.

```python
def test_prepare_fm030_does_not_divide_an_already_absolute_spread(monkeypatch):
    import pandas as pd
    import numpy as np
    raw = pd.DataFrame({
        "timestamp": pd.date_range("2024-01-01", periods=3, freq="15min"),
        "open": [2000.0, 2000.0, 2000.0],
        "high": [2001.0, 2001.0, 2001.0],
        "low": [1999.0, 1999.0, 1999.0],
        "close": [2000.0, 2000.0, 2000.0],
        "volume": [1.0, 1.0, 1.0],
    })
    class _Pipe:
        def __init__(self, work):
            self.work = work
        def run(self):
            df = self.work.copy()
            df["ema_spread"] = 2.0  # already FM-030 under atr_absolute
            df["atr"] = 0.001
            df["close"] = 2000.0
            return df, None
    monkeypatch.setattr("features.feature_pipeline.FeaturePipeline", _Pipe)
    fm030, _fwd, _years = prepare_fm030_series(raw, horizon=1)
    assert np.allclose(fm030, 2.0)  # current code returns 2.0/2000 = 0.001
```

## PACKET B-0138

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/band_validation.py:221-230` | When `_trans_dist` returns `(nan, nan)`, `d <= real_dist` is false for every draw, so `le` stays 0 and `p = 1/(n_perm+1)`. The sibling persistence loop coerces a nan null rate before comparing (`band_validation.py:201`). `evaluate_partition` also requires `real_mean_distance < null_mean_distance` (`:366-367`), and `nan < x` is false, so the verdict gate stays shut. The returned `p` itself still reads as a strong adjacency result. | Undefined distance yields a nan `p` (or `p=1`) and does not look like a rejection of the shuffle null. | `labels=[None, None, None]`, `order=["A","B"]`, `n_perm=99`. `real_mean_distance` is nan and `p=0.01`. | Med | 88 | If `real_dist` is non-finite, return `p=nan` and skip the `<=` count. Mirror the persistence nan guard. |
| 2 | `src/research/band_validation.py:166-167` | A transition is counted only when two adjacent indices are both labelled. `A, None, B` contributes no pair, so the A→B change is omitted. Remaining pairs are the ones with no hole, which are the stickier ones, so mean distance falls and a small `p` becomes easier. | Unlabeled bars are excluded by dropping them, then measuring transitions on the remaining labelled sequence, so A→B is still one transition. | Codes `0, -1, 3`. `_trans_dist` returns nan (no adjacent labelled pair). The labelled subsequence has distance 3. | Med | 72 | Compute `_trans_dist` on `codes[codes != -1]`. |
| 3 | `src/research/band_validation.py:309-323` | Stability is Spearman of per-band means between `uniq_years[0]` and `uniq_years[-1]` only. A middle year is invisible. A stub year made of horizon-tail nan forwards still occupies an endpoint; if that year has fewer than `min_cell` finite rows, `stability_rho` stays nan and `stability_pass` is false. | The ordering is stable across the years that actually have usable samples, including years between the endpoints. | Means by band: 2020 `[1,2,3]`, 2021 `[3,2,1]`, 2022 `[1,2,3]`. Code compares 2020 with 2022, `stability_rho=1`, and the 2021 reversal never enters. | Med | 86 | Require every consecutive usable year-pair to clear `stab_min`, or aggregate those rhos. Drop years below `min_cell` before choosing endpoints. |

`_rankdata` average-ties and `bootstrap_ci` percentile bounds match their docstrings. Monotonicity uses Spearman against band index, which is the `rho_min` contract on `BandValidationParams`. Adjacent separation requires the lower band's CI to sit entirely under the upper band's CI, so a wrong-way gap does not count as separated.

Need to see: none. Not executed this session.

STATUS: DONE
checked: 2026-10-24
