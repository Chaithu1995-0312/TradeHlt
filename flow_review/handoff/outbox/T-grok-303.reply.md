I'll read the handoff and follow it exactly, using only file reads and search. No edits and no commands.The packet has six reviews. I'll read the functions those packets depend on and judge only what the source shows.## PACKET B-0151

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `scripts/research/build_clean_labels_tn_env.py:93-99` against `src/research/clean_labels/builder.py:88-95` | The named caller builds `BuildConfig` with `instrument`, `max_units`, `source_path`, `candle_path`, and `builder_entrypoint` only. The dataclass requires `max_forward` and `cost_bps` and has no defaults, and this caller does not go through `from_dict`. Construction raises `TypeError` before `build_dataset`. | The entrypoint passes the frozen protocol horizon and cost (`MAX_FORWARD` 40, `COST_BPS` 12.0) or calls `BuildConfig.from_dict` with those keys present. | `BuildConfig(instrument="BNBUSDT", max_units=None, source_path="logs/x.jsonl", candle_path="data/BNBUSDT_M15.csv", builder_entrypoint="scripts/research/build_clean_labels_tn_env.py")` | High | 95 | Pass `max_forward=MAX_FORWARD` and `cost_bps=COST_BPS` from `research.clean_labels.protocol` at that call. |
| 2 | `src/research/clean_labels/builder.py:486-508` with `src/research/clean_labels/protocol.py:28-29` and `84-90` | `freeze.json` and `protocol_hash` are `freeze_block()`, whose `max_forward` is 40 and `cost_bps` is 12. `dataset_meta.json` `config` is `asdict(result.config)`, which is whatever `from_dict` stored. Labels are walked with the config values (see B-0152). | The freeze, the hash, and the walk share one horizon and one cost. A config that differs from the freeze is refused. | `from_dict` with `max_forward=5`, `cost_bps=0`. Meta config says 5 and 0. `freeze.json` still says 40 and 12, and the hash matches a 40-bar, 12 bps build. | Med | 90 | In `build_dataset`, raise if `cfg.max_forward != MAX_FORWARD` or `cfg.cost_bps != COST_BPS`. |

`from_dict` itself keeps an explicit `max_units: null` (`require_all` only checks key presence, `strict_config.py:123-129`). The hardcoded `gate_l_checklist` trues are protocol declarations; `n_closed_ge_floor` is the real `train_eligible` bool (`builder.py:132-134`).

Need to see: none.

Execution: UNVERIFIED (no code was run).

High-issue test (written to fail on the current source; not executed):

```python
def test_clean_label_entrypoint_can_construct_buildconfig():
    from research.clean_labels.builder import BuildConfig
    from research.clean_labels.protocol import COST_BPS, MAX_FORWARD
    cfg = BuildConfig(
        instrument="BNBUSDT",
        max_units=None,
        source_path="logs/x.jsonl",
        candle_path="data/BNBUSDT_M15.csv",
        builder_entrypoint="scripts/research/build_clean_labels_tn_env.py",
    )
    assert cfg.max_forward == MAX_FORWARD
    assert cfg.cost_bps == COST_BPS
```

## PACKET B-0152

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/clean_labels/builder.py:167-170` | After `extract_feature_vector`, a vector whose length is `CANONICAL_FEATURE_DIM` (79, `feature_schema.py:169`) drops only `MACD_HIST_RAW_IDX`, leaving 78, then returns `None` because 78 is not `LEGACY_FEATURE_DIM` (38). The fallback returns `None` whenever any current canonical key is missing, so a 38-key legacy dict is also rejected. `LEGACY_FEATURE_NAMES` already drops that one index plus the 40 later names (`builder.py:36-64`: 9+6+17+8), which is why the import guard can still equal 38. | Project the vector with the same exclusion as `LEGACY_FEATURE_NAMES`, in that order, so a full canonical dict becomes the frozen 38-vector. | A feature dict with every `CANONICAL_FEATURES` key set to `0.0` (session and trend numeric). Extractor returns 79 floats. `_feature_vector` returns `None`. `label_one_unit` returns `bad_features`. The same happens for a dict that has only the 38 legacy names. | High | 96 | Build `vec` by name from `LEGACY_FEATURE_NAMES` (apply `SCHEMA_V3_ALIASES` / `SCHEMA_V5_ALIASES` before the lookup). Do not drop a single index from the live 79-vector. |
| 2 | `src/research/clean_labels/builder.py:253` and `:316-318` | `cfg.max_forward < 0` is sliced as `candles[idx+1 : idx+1+negative]`. A negative end index is counted from the tail, so the slice is a long span. `cost_bps < 0` makes `cost_r` negative, so `y_R_net = rr_achieved - (negative)` adds the cost back. | Non-positive `max_forward` is `bad_geometry` / a config error. Negative `cost_bps` is refused. The frozen cost stays a haircut. | 1000 candles, signal at index 10, `max_forward=-50`. Slice is `candles[11:-39]` (a long window), not empty. Separately, `cost_bps=-12`, `entry=100`, `risk=1` gives `cost_r=-0.12`. | Med | 90 | Reject `max_forward <= 0` and `cost_bps < 0` before the walk. |
| 3 | `src/research/clean_labels/builder.py:404-407` | The cap check increments `n_raw` and then `break`s. The record that hits the cap is not a row and not a skip. | Stop before counting a record that will not be classified, so `n_raw == n_clean + sum(skips)` for a capped build. | `max_units=1` and two valid records. First row is kept. Second record makes `n_raw=2` and breaks. `n_clean=1`, `skips` empty. | Low | 88 | Increment `n_raw` only after the cap check, and `break` without counting the unprocessed record. |

`signal_geometry` (`forward_walk.py:80-102`) places the stop and target from `direction` and `atr * mult`. Outcome strings used here are `TP_HIT` / `TIMEOUT` (`forward_walk.py:240` and `:250`). `horizon_excursion` always returns `mae_r` (`forward_walk.py:419-420`). `y_R_net` uses the same `bps/10000 * entry / risk` ratio as `CostModel.cost_r` (`costs.py:38-39`). Candle `.index` from `load_candles` is the enumerate index (`bnbusdt_trade_anatomy.py:100-109`), which matches `entry_index`.

Need to see: none. `hashlib.sha256` is the unresolved `?.sha256`. `research.contracts.Signal` is the unresolved `Signal`.

Execution: UNVERIFIED (no code was run).

High-issue test (written to fail on the current source; not executed):

```python
def test_feature_vector_projects_live_schema_to_legacy_38():
    from features.feature_schema import CANONICAL_FEATURES
    from research.clean_labels.builder import LEGACY_FEATURE_DIM, _feature_vector
    feats = {name: 0.0 for name in CANONICAL_FEATURES}
    vec = _feature_vector(feats)
    assert vec is not None and len(vec) == LEGACY_FEATURE_DIM
```

## PACKET B-0153

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/cli.py:120-122` | `pooled_months` is the first truthy per-instrument span. `goal_report_for_edge` then divides `rr.pooled` (the sum of trades) by that one span. | The pooled window is the calendar the pooled trades were observed on. A missing span skips `trades_per_month` for the pooled block. | `AAA` span 1.0 month and 0 trades, `BBB` span 24 months and 100 trades, `AAA` first in `csv_map`. Pooled `trades_per_month` is `100/1.0`. The book spanned 24 months. | Med | 86 | Use the max of the parsed spans. Pass `None` when any instrument failed, so the pooled criterion skips. |
| 2 | `src/research/goal_alignment.py:53-57` | A corpus with fewer than 2 timestamps, or an all-NaT column, returns `1.0` (one month). A 2-row corpus whose endpoints are 15 minutes apart takes the other branch and floors at one day (`1/30.437` months). The docstring says the floor is one bar's worth of months. | Both branches use the same positive floor. The docstring's floor is the floor the code returns. | One-row CSV: return is `1.0` month. Two bars 15 minutes apart: return is about `0.0329` months. The shorter file gets the longer span, so the same trade count looks ~30x less frequent on the one-row file. | Med | 90 | Return `1.0/30.437` from the early branch so it matches the one-day floor already used below. |

`avg_rr = expectancy_rr` and the omitted `max_drawdown_pct` are the documented proxies in the module docstring (`goal_alignment.py:18-22`). The outer `except` around `goal_report.json` is the stated non-blocking path (`cli.py:130-133`). `_git_commit` is `provenance.git_commit` (`cli.py:51`). Empty control samples make `permutation_p_value` return `1.0` (`qualification.py:122-123`); that function is not in this packet's gate.

Need to see: none.

Execution: UNVERIFIED (no code was run).

## PACKET B-0154

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/costs.py:226-245` | An inline `swap` object is kept whenever it is non-empty. Status is checked only on the sidecar path (`:234`). Numeric `swap_long_usd_per_oz` / `swap_short_usd_per_oz` are copied even when `swap.status` is not `MEASURED`. The model is still returned with `status=MEASURED`. | Inline swap uses the same rule as the sidecar: a status outside `_USABLE_STATUS` leaves both night fields `None`. A later `nights_held > 0` then raises `UnmeasuredCostError` instead of treating carry as free. | `statuses` for spread, commission, and `slippage_stop` are `MEASURED`, `c_per_side.status` is `MEASURED`, components are half-spread `0.045`, commission `0.04`, stop slip `0.09`. `swap` is `{status: INSUFFICIENT_DATA, swap_long_usd_per_oz: 0.0, swap_short_usd_per_oz: 0.0}`. Result: `swap_long_per_night == 0.0`. `cost_price(nights_held=1)` does not raise and adds no carry. | High | 93 | If inline `swap.get("status")` is not in `_USABLE_STATUS`, ignore the numeric fields and leave both night rates `None`. |
| 2 | `src/research/cli.py:43-45` | The instrument key is `stem.split("_")[0]`. A later path with the same key overwrites the earlier one. No error. | Two files that reduce to one instrument fail the run. The qualification report is not written on a silently truncated universe. | `data/BTCUSDT_M15.csv` and `data/BTCUSDT_spot_M15.csv` under pattern `*_M15.csv` (the research config pattern, `configs/research/research_config.json:34`). Sorted order keeps only the second path under `BTCUSDT`. | Med | 88 | If `instrument` is already in `csv_map`, raise with both paths. |
| 3 | `src/research/qualification.py:78-84` | Exit-aware `net_rr` is called with `exit_kind` and `direction` only. `nights_held` stays at its default `0` (`costs.py:322-336`), so a measured overnight debit is never added on this gate. | When the bound model is `ComponentCostModel` and the outcome spans one or more nights, pass that night count. An unmeasured swap then fails closed inside `cost_price`. | Long `SL_HIT`, `swap_long_per_night=-0.50`, outcome held across one night. Gate 6's net R equals spread + commission + stop slip, with the `0.50` debit omitted. | Med | 76 | Pass `nights_held` derived from `o.signal.timestamp` and `o.duration_candles`. |

`_split_is_oos` matches its docstring (per-instrument chronological cut, then pool). With no controls, `permutation_p_value` returns `1.0`, so gate 6 cannot pass. `instruments: "ALL"` skips the list filter on purpose (`config.py:223`, research config `instruments` is the string `ALL`).

Need to see: none. `EdgeAggregator.aggregate` and `CostModel.net_rr` were read far enough to check the cost arguments (`costs.py:41-43` and `:322-336`).

Execution: UNVERIFIED (no code was run).

High-issue test (written to fail on the current source; not executed):

```python
def test_inline_unmeasured_swap_stays_unmeasured():
    from research.costs import MEASURED, ComponentCostModel
    manifest = {
        "statuses": {"spread": MEASURED, "commission": MEASURED, "slippage_stop": MEASURED},
        "c_per_side": {
            "status": MEASURED,
            "components": {
                "half_spread_usd": 0.045,
                "commission_per_oz_usd": 0.04,
                "stop_slippage_usd": 0.09,
            },
        },
        "swap": {
            "status": "INSUFFICIENT_DATA",
            "swap_long_usd_per_oz": 0.0,
            "swap_short_usd_per_oz": 0.0,
        },
    }
    model = ComponentCostModel.from_manifest(manifest, instrument="XAUUSD", source="t")
    assert model.swap_long_per_night is None
    assert model.swap_short_per_night is None
```

## PACKET B-0155

no findings

`main` registers `run` → `cmd_run` and `qualify` → `cmd_qualify`, with `dest="command"` required (`cli.py:228-248`). That matches the module docstring: argparse wires into the runner and does not own the gate math.

Need to see: none.

Execution: UNVERIFIED (no code was run).

## PACKET B-0156

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/conditional_entropy_grid.py:44-47` | A timestamp that is not a `datetime` and has no parseable hour returns `0`. `bar_features` then labels that bar with whatever session owns hour 0. | A timestamp with no hour leaves the cell empty (the same `""` already used before `valid_from`), so it stays out of the partition. | `timestamp="not-a-time"`, ATR and momentum otherwise valid, windows `{"ASIA": [0, 7], "LONDON": [7, 13], "NEWYORK": [13, 21]}`. The cell is `ASIA\|...` . | Med | 93 | On `IndexError` / `ValueError`, return `None` and skip the cell in `bar_features`. |
| 2 | `src/research/conditional_entropy_grid.py:37-45` | The docstring says the UTC hour. An aware `datetime` returns `ts.hour` (the wall hour of its own timezone). An ISO string uses the first two hour characters and ignores the offset. | Convert to UTC before reading the hour. | `datetime(2026, 7, 15, 22, tzinfo=timezone(timedelta(hours=3)))` is 19:00 UTC. The function returns `22`. The string `"2026-07-15T22:00:00+03:00"` also returns `22`. | Med | 90 | If the value is aware, return `astimezone(timezone.utc).hour`. If the string has an offset, parse it and convert to UTC. |
| 3 | `src/research/conditional_entropy_grid.py:109` | `mom_lookback < 0` indexes `closes[i - (negative)]`, which is a later close, and that value is part of the cell label. | Momentum is the trailing close change over a positive lookback. A non-positive lookback produces no cell. | `mom_lookback=-1`, `closes=[1, 2, 100]`, `i=1`. The code uses `closes[2] - closes[1]`. The trailing change is `closes[1] - closes[0]`. | Med | 86 | If `mom_lookback <= 0` or `atr_period <= 0`, leave every cell `""`. |

`vol_terciles` uses `np.percentile` at `100/3` and `200/3` after dropping non-positive ATR. `process_characterization.digitize_states` uses those same percentiles (`process_characterization.py:37-38` and `:154-155`), and `atr_series` uses the same trailing window as this loop (`process_characterization.py:63-65`). Partial warmup ATR therefore sits in both cuts. `vol_label` ties match `digitize_states` (`av <= lo` then `av <= hi`).

Need to see: none.

Execution: UNVERIFIED (no code was run).

STATUS: DONE
checked: 2026-10-24
