I will read the handoff and follow it using only file reads and search. No files will be edited and no commands will be run.The packet file is long. I am listing every packet banner so none are skipped, then I will read the code each packet cites.## PACKET B-0157

no findings

Need to see:
- none. `horizon_pairs` uses `cells[t]` and `close[t+h] >= close[t]` over `range(valid_from, n - horizon)`, which matches the module rule for the next-h sign. `candidate_cells` filters `n >= min_n` and `abs(p_up - 0.5) >= dir_floor`. The phase-B grid lists horizons `1, 3, 5, 10, 20` (`configs/research/research_config_phase_b.json`). No Python was run; that reading is source-only.

No High issues.

## PACKET B-0158

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/config.py:131 | `bool(sg["apply_signal_defaults"])` treats any non-empty string as true. JSON `false` is a real bool and stays false. The string `"false"` becomes true and is written into `_canonical` as `true`. | Keep a JSON boolean as the boolean the harness uses. Reject any other type so a false flag cannot become true. | `signal.apply_signal_defaults = "false"` loads as `apply_signal_defaults is True`. Spine configs treat that flag as the switch that keeps the spine SL/TP. | Med | 78 | Require `isinstance(value, bool)` and raise `ValueError` otherwise. On-disk research configs use JSON booleans (read, not executed). |
| 2 | src/research/config.py:156-157 | `"entry_ttl" in fw` is true when the key is present and the value is `null`. `int(None)` then raises `TypeError`. | A missing key stays `None` and out of the hash. An explicit null should fail as a config error, or be defined as absent. | `forward_walk.entry_ttl: null` | Low | 92 | If the value is `None`, raise `ValueError` that names `entry_ttl`. |
| 3 | src/research/config.py:151 and :223 | `instruments` is stored as the same object that arrived in the dict. `sha256` is the JSON snapshot taken at `json.dumps`. A later in-place edit of a list changes the live universe and leaves the hash unchanged. The string `"ALL"` has no in-place edit. | The hashed config and the object used for the run stay the same value. | `instruments: ["BTCUSDT"]`, then `cfg.instruments.append("ETHUSDT")`. `sha256()` is unchanged. | Low | 70 | Copy a list (`list(uk["instruments"])`) before it enters `meaningful` and the dataclass. |

Need to see:
- none. `sha256` hashes `_canonical` only (`config.py:237-238`). `job_kind` is left out of that JSON on purpose (`config.py:67-69`). That matches the field comment, so it is not a finding. No Python was run.

No High issues.

## PACKET B-0160

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/controls/always_long.py:35-43 | `atr(...) <= 0` drops a non-positive ATR. A NaN ATR fails that comparison, so `detect` still returns a long `Signal` with `atr` NaN. `research.indicators.atr` returns NaN when a true range is NaN (mean of NaNs). | Treat a non-finite ATR the same as a non-positive ATR: emit no signal. | Window whose latest high is NaN. `atr` is NaN. Return value is one long `Signal`. | Low | 86 | Gate with `a <= 0 or a != a` (or `math.isfinite`). |

Need to see:
- none. `Signal` (`src/research/contracts.py:45-60`) takes the fields this call passes. `atr` is a price-unit mean of true range (`src/research/indicators.py:12-28`). No Python was run.

No High issues.

## PACKET B-0161

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/controls/random_baseline.py:42-53 | Same NaN hole as the always-long control: `a <= 0` does not catch NaN, and a `Signal` is returned. Direction still comes from `random.Random(f"{seed}:{instrument}:{bar.index}")`, which is reseeded from those three values on every call. | Emit no signal when ATR is not a finite positive price distance. | Same NaN high as B-0160. A long or short `Signal` is returned with `atr` NaN. | Low | 86 | Use the same finite check as B-0160. |

Need to see:
- none. Both variants are registered with `long_prob` 0.5 and 0.7 under distinct `name`s (`src/research/controls/__init__.py:12-13`). `Signal` accepts this call. The seed string was not executed.

No High issues.

## PACKET B-0163

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/timeframe_ladder/stop_floor.py:37-40 | `atr <= 0` and `risk <= 0` raise. A NaN fails both comparisons, so the function does not raise. `risk >= floor` is also false for NaN, and the widen branch returns NaN prices with `floored` true. `_f` (`run.py:98-104`) turns the CSV token `"nan"` into a NaN float, so this is reachable from a journal cell. | Reject a non-finite ATR or a non-finite price. The error text already says ATR and risk must be positive. | `apply_stop_floor(100, 99, 102, 104, float("nan"), "long")` returns a floored dict of NaNs. | Med | 90 | Raise unless `math.isfinite` holds for `entry`, `sl`, `tp1`, `tp2`, `atr`, and `risk`. |
| 2 | src/research/timeframe_ladder/run.py:150-159 | `_event_prices` returns `None` when metadata is missing and when metadata is present but any of `price`, `sl`, `tp1`, `tp2` is missing or non-numeric (`_f` swallows `TypeError` and `ValueError`). `walk_journal` (`run.py:204-209`) treats that `None` as “no TRADE_OPENED metadata” and walks journal prices. The journal SL is the fill-adjusted floor and is specified for use only when no matching event exists (`run.py:173-174`). | A matching `TRADE_OPENED` with an unusable price should fail that trade, and stay off the journal-price path. | Event metadata `{price: 2300, sl: 2290, tp1: 2320, tp2: ""}` plus a journal row for the same id. `_event_prices` is `None`. The walk uses `entry_raw` / journal `sl`. | Med | 80 | Return a distinct incomplete result, or raise, when the event exists and a price does not parse. Reserve `None` for a missing metadata object. |

Need to see:
- none for the two rows above. `FLOOR_ATR_MULT` is `1.5` (`stop_floor.py:9`). Journal `live_atr` is documented as price-unit ATR (`backtest_v2.py:603`, `crt_engine_v2.py:4338`). `xau_measured_cost_model` matches the F-082 magnitudes and sets `entry_slippage_basis` to the stop proxy; that is the known F-082 calibration, so it is not re-reported. `walk_journal` passes `nights_held=0` (`run.py:286-293`); that call is outside the reviewed functions and was not scored. No Python was run.

No High issues.

## PACKET B-0164

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/cross_family_join.py:60-63 | The helper drops the source key and stores `{value: value}`. `normalize_run_id` (`cross_family_join.py:30-48`) then returns every id unchanged, so unequal recorded run ids stay unjoined. The module contract is exact `run_id` match, or an alias map whose evidence is `preexisting_run_ids`. | Map each recorded preexisting value to the caller-supplied preferred id (the layer-trace emitter `run_id`). | `{"runtime.ReportWriter.run_id": "run_20240522_143000"}` becomes `{"run_20240522_143000": "run_20240522_143000"}`. `join_on_run_id` of `lt_20240522_143000_XAUUSD` to `run_20240522_143000` with that map is empty. The fixture test builds `{SCAN_RUN: LT_RUN}` by hand and does not call this helper. | Med | 84 | Take `preferred: str` and set `out[s] = preferred` for each non-empty string value. |
| 2 | src/research/cross_family_join.py:61-63 | `str(val).strip()` turns `None` into the alias `"None"`. A non-string value becomes its Python repr and is stored as a run id. | Skip values that are not non-empty strings. | `{"utils.logging_config.RUN_ID": None}` yields `{"None": "None"}`. | Low | 90 | Accept only `isinstance(val, str)` after `strip()`. |

Need to see:
- Production opportunity `timestamp` versus layer-trace `bar_ts.isoformat()` (`layer_trace.py:263`) was not compared on a real file. `_as_dt` keeps a naive datetime and an offset-aware datetime as different keys (`cross_family_join.py:18-27`). Scoring that as a defect would require treating those clocks as the same instant. UNVERIFIED by run. No Python was run.

No High issues.

STATUS: DONE
checked: 2026-10-26
