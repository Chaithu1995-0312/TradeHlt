I'll read the handoff and follow it with file reads and search only. No edits and no commands.Six packets are in the batch. I'll check an existing reply's shape, then read the source the packets leave unresolved.The packet's own comments and the omitted helpers decide several of these. I'll read those next.Reviewed all six packets in `C_batch29` from source. Nothing was executed, so every finding below is unverified by a run.

## PACKET C-0137

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see:
- `CrtPhaseObservation` is a frozen dataclass at `src/msip/market_state_vector.py:78-89`. `observe_crt_state` only reads the snapshot.
- The inferred edge `observe_crt_state → emit_jsonl → stable_json_bytes` is not a call. `stable_json_bytes` (`src/msip/shadow_emitter.py:294-298`) uses the same `json.dumps` options as `emit_jsonl`; the file writer adds a trailing `\n`. Callers in `scripts/analysis/run_msip_shadow.py` and `scripts/research/run_h_msip_001.py` pass string `crt_state` and an int `bar_index`.
- `research.indicators.atr` is not on this flow. Runtime not executed (UNVERIFIED).

## PACKET C-0138

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/msip/shadow_emitter.py:164 and :197-200 and :251-254 | A dropped HOW label sets `invalid_how` and `partial`. A missing twin that is also a source feature already set `partial` at line 164. The status ladder tests `invalid_how and partial` first, so the status is `PARTIAL`. The `INVALID_HOW` arm is unreachable. | A label dropped because a continuous twin is missing should be status `INVALID_HOW`, which this function, the comment at line 189, and `MarketStateVector.status` all name as a distinct status. | `liquidity_distance=0.2`, `liquidity_pressure_score` absent, bands `[{label: low, lt: 0.5}, {label: high}]`, every other source feature present. The label is omitted and `status` is `PARTIAL`. | Med | 88 | Give `invalid_how` priority over `partial`. Removing only the `partial = True` on line 200 still leaves default dimensions on `PARTIAL`, because line 164 already set it. Not executed (UNVERIFIED). |
| 2 | src/msip/shadow_emitter.py:194-196 | `per_label_band_source_path` is always `msip_shadow.dimensions.<dim>.label_bands`, including when `_resolve_label_bands` took `instrument_overrides` or `timeframe_overrides`. Timeframe bands replace instrument bands wholesale (lines 110-118). | The path should name the override that supplied the bands that were applied. | Base bands map `0.9` to `high`. An XAUUSD override maps `0.9` to `spike`. The vector label is `spike` and the provenance path still points at the base key. | Med | 92 | Record `instrument_overrides.<symbol>.label_bands` or `timeframe_overrides.<tf>.label_bands` when that branch supplied `bands`. Not executed (UNVERIFIED). |
| 3 | src/msip/shadow_emitter.py:112-117 and :94-97 | Override `label_bands` are stored raw by `_parse_dimension` (`interpretation_config.py:197-219`) and applied without the loader's `max` → `lt` mapping (`interpretation_config.py:165`). A band with no `lt` matches immediately. | Override bands should use the same `lt` / `max` normalization as dimension bands before `_apply_label_bands`. | Override `[{"label": "low", "max": 0.5}, {"label": "high"}]` with primary `0.9`. The same list on the dimension's own `label_bands` yields `high`. The override yields `low` for every finite value. | Med | 90 | Run override bands through `_validate_label_bands` inside `_resolve_label_bands`. A non-numeric `lt` currently raises `ValueError` mid-bar from `float(lt)`. Not executed (UNVERIFIED). |
| 4 | src/msip/shadow_emitter.py:240-249 | `continuous_twins_present` is `True` when any label was attached, and `None` when none were. A second dimension can drop its label for missing twins in the same call. | The flag should be false when any configured label was dropped for missing twins. | Liquidity label emitted, candle-quality `wick_size` missing so `candle_quality_label` is dropped. Provenance says `continuous_twins_present: true`. | Low | 84 | Set the flag false when `invalid_how` is set. Not executed (UNVERIFIED). |

Need to see:
- `HOW_LABEL_SPEC` (`src/msip/interpretation_config.py:57-94`): every default twin is also a default source feature, which is why row 1 stays on `PARTIAL` for an unmodified dimension.
- `_jsonable` (`market_state_vector.py:92-113`) maps non-finite floats to `None` before the twin check. `_get_feature` is a plain key lookup (`shadow_emitter.py:81-84`).
- `include_provenance` is required at load (`interpretation_config.py:282`) and has no reader. Provenance is always attached. SPEC UNKNOWN, so this is a documentation gap, not a second defect.
- Line 100 assigns the last label when no `v < lt` matches. SPEC UNKNOWN whether the top band is open. Not scored.
- Whether `bar_features` can contain `pd.NA` is unproven. `_is_missing` leaves it as present. Runtime not executed (UNVERIFIED).

## PACKET C-0116

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/interpreters/adapter.py:53-63 | `is_directional` true is enough to build a `Signal`. `float()` keeps NaN and Inf. `signal_geometry` (`src/research/measurement/forward_walk.py:88-92`) rejects only `risk_distance <= 0`. `nan <= 0` and `inf <= 0` are false, so the walk continues. | A Signal should carry a finite entry, a finite positive ATR, and finite positive SL/TP multiples. | `direction=Direction.LONG`, `entry=100.0`, `sl_atr_mult=1.0`, `tp_atr_mult=2.0`, `atr=float("nan")`, confidence and strength `1.0`. `detect` returns that Signal. | Med | 86 | Reject the event when any of those five geometry fields is non-finite or the risk distance is non-positive. Same hole as C-0117. Not executed (UNVERIFIED). |

Need to see:
- `Direction.LONG.value` is `"LONG"` (`state_identity.py:79-83`), so `.lower()` is `"long"`, which `Signal` requires (`research/contracts.py:55`).
- `Candle.index` defaults to `0` (`crt_engine_v2.py:130`). `qualify_interpreter.py:205` assigns `c.index = i` before `detect`. The `idx is None` return does not treat `0` as missing.
- `?.observe` on this chain is `Interpreter.observe`. Runtime not executed (UNVERIFIED).

## PACKET C-0117

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/interpreters/contract.py:80-84 | The predicate is five `is not None` checks. NaN and Inf pass. The docstring says this is full trade geometry the adapter can turn into a Signal. | Non-finite entry, ATR, or multiples should make `is_directional` false. | `InterpreterEvent(kind=DOUBLE_TOP_BREAKOUT, confidence=1, strength=1, direction=Direction.LONG, entry=float("nan"), sl_atr_mult=1, tp_atr_mult=2, atr=float("nan")).is_directional` is true. | Med | 86 | Require `math.isfinite` on `entry`, `atr`, `sl_atr_mult`, and `tp_atr_mult`, and require the resulting risk distance to be positive. Not executed (UNVERIFIED). |

Need to see:
- No interpreter under `src/interpreters/` sets `Direction.NONE`. A `NONE` direction would also pass this predicate because it is not `None`. That path is unused.
- `_validate` does not inspect these geometry fields. Its listed checks are kind, direction type, and unit-interval confidence/strength. Runtime not executed (UNVERIFIED).

## PACKET C-0118

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see:
- `_require_unit` (`contract.py:112-114`) raises `InterpreterError` when `not (0.0 <= float(value) <= 1.0)`. NaN confidence fails that test because the comparison is false.
- The frozen tooth list (`contract.py:20-22`) is kind, direction type, unit confidence/strength, non-empty `trace_id`, and present `observation_time`. Geometry finiteness is the C-0117 predicate, not this validator.
- `_trace_id` (`contract.py:148-151`) is the bar timestamp via `strftime`, not the wall clock. Runtime not executed (UNVERIFIED).

## PACKET C-0119

F-028 is already recorded and is not repeated.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/interpreters/point_and_figure.py:61-63 and :69-71 | A reversal assigns the new column extreme and does not run the pass check. The check runs only on a later bar that extends that column (`b > col_top` or `b < col_bottom`). A reversal bar that already gaps through the prior same-direction extreme emits nothing, and a later bar that does not make a new extreme never repairs it. | The docstring at lines 34-35 records the double-top or double-bottom on the bar where the new column's extreme first passes the prior same-direction extreme, including the bar that opens the column. | `closes=[10, 14, 18, 15, 12, 10, 13, 7, 8]`, `box=1`, `reversal=3`. At index 7 the new O extreme is 7 and the prior O low is 10. `_pnf_signals` returns `[]`. | High | 86 | After the reversal assignment, apply the same `prev_x_top` / `prev_o_bottom` test to the new extreme. Not executed (UNVERIFIED). |
| 2 | src/interpreters/point_and_figure.py:57-60 and :65-68 | Every later bar that sets a new extreme beyond the prior column appends another breakout. The series in `test_double_top_breakout_detected` appends at index 14 (`mag=1`) and index 15 (`mag=2`). | The function docstring records the bar where the extreme first passes the prior extreme. | `closes=[100, 101, 102, 103, 104, 105, 104, 103, 102, 101, 102, 103, 104, 105, 106, 107]`, `box=1`, `reversal=3`. Two `DOUBLE_TOP_BREAKOUT` rows. `_observe` then emits again when either index is the last bar of the window. | Med | 72 | Append only on the crossing from `<= prev` to `>` (and the O mirror). The module sentence can also be read as “the column is above the prior top,” so this row stays at 72%. Not executed (UNVERIFIED). |
| 3 | src/interpreters/point_and_figure.py:105-107 and :38 | `box <= 0` returns no signal. `float("nan") <= 0` is false, so a NaN ATR reaches `math.floor(price / box)` and raises `ValueError`. | A non-finite box should take the same empty-signal path as a non-positive box. | One window whose `atr()` is NaN because a high or low is NaN. `box` is NaN and `_observe` raises `ValueError`. | Med | 90 | Guard with `math.isfinite(box) and box > 0`. Not executed (UNVERIFIED). |
| 4 | src/interpreters/point_and_figure.py:117-118 and :143-144 | Early returns leave `_last_explain` as the previous signal. `explain()` returns that dict. The adapter does not read `explain()`. | A reading with no events should explain “no signal”, matching the initial value at line 95. | `observe` on a breakout window, then `observe` on a 21-bar flat window. The second reading has no events and `explain()` still describes the breakout. | Low | 90 | Set `_last_explain` to the no-signal dict on every return that does not emit. Not executed (UNVERIFIED). |

Need to see:
- `atr` (`src/research/indicators.py:12-28`) is the mean of price-unit true range over the last `period` bars, not close-relative FM-041. The single current-window box is a causal function of bars available at the last close. The last-bar filter is the no-lookahead guard the module states.
- `InterpreterEvent` is the frozen event at `contract.py:61-74`. Runtime not executed (UNVERIFIED).

```python
def test_double_bottom_on_reversal_bar_is_recorded():
    from interpreters.contract import EventKind
    from interpreters.point_and_figure import _pnf_signals
    closes = [10, 14, 18, 15, 12, 10, 13, 7, 8]
    sigs = _pnf_signals(closes, box=1.0, reversal=3)
    bottoms = [s for s in sigs if s[1] is EventKind.DOUBLE_BOTTOM_BREAKDOWN]
    assert bottoms and bottoms[0][0] == 7
```

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
