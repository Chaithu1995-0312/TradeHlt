reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET B-0316

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. Read `ComponentCostModel.from_manifest` in `src/research/costs.py`; no additional defect established within this function.

High-issue pytest tests: None.

## PACKET B-0317

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/probes/excursion.py:54-55` | References `GAP_THRESHOLD`, which is neither defined nor imported in this module. A complete valid window passing certification reaches a `NameError`. | Return the excursions and gap flag for a complete valid window. | Signal bar followed by one ordinary OHLC bar; `atr=1`, `horizon=1`. | High | 100 | Define or import the gap threshold. The original probe declares `timedelta(minutes=30)` at `scripts/analysis/p001_excursion_probe.py:102`. |
| 2 | `src/research/probes/excursion.py:47` | Compares kernel excursions against unrounded extrema with tolerance `1e-10`, although the kernel rounds `mfe` and `mae` to six decimals in `src/research/measurement/forward_walk.py:434-435`. Valid higher-precision prices can trigger a false certification failure. | Account for the kernel’s output precision when certifying equivalent measurements. | Entry `100`, future high `100.1234564`, low `99.9`, `atr=1`, `horizon=1`: kernel MFE is `0.123456`; the twin differs by approximately `4e-7`. | Med | 100 | Compare at matching precision or use a tolerance covering six-decimal rounding. |

Need to see: None for these findings. Read `Signal`, `forward_walk`, and its result construction. Actual frequency of higher-precision inputs is **UNVERIFIED**.

Proposed pytest for High issue 1; **not created or run—execution UNVERIFIED**:

```python
def test_excursion_returns_complete_window():
    from datetime import datetime, timedelta
    from research.probes.excursion import excursion

    ts = datetime(2026, 1, 1)
    corpus = [
        dict(index=0, ts=ts, open=100.0,
             high=101.0, low=99.0, close=100.0),
        dict(index=1, ts=ts + timedelta(minutes=15), open=100.0,
             high=101.0, low=99.0, close=100.5),
    ]

    assert excursion(corpus, 0, 1.0, 1) == {
        "up": 1.0,
        "down": 1.0,
        "spans_gap": False,
    }
```

## PACKET B-0318

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. The implementation recursively checks dictionary keys through dictionaries and lists against the module’s declared forbidden keys. No violation established for the JSON artifact object shape.

High-issue pytest tests: None.

## PACKET B-0319

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/probes/persistence.py:7-17` | Starts elapsed time at zero after skipping the starting SWEEP, then adds each destination episode’s entire duration before recording its arrival. Lags therefore measure the wrong interval and can reverse within-horizon classifications. | Measure arrival from the starting SWEEP decision to the destination episode’s start, as specified in `scripts/analysis/sweep_state_persistence_probe.py:36-41`. | Episodes `[SWEEP:30 bars, DISPLACEMENT:1 bar]`, `start_k=0`, `horizon=20`: reports displacement reached with lag `1`, although it starts 30 bars after SWEEP entry. Conversely, `[SWEEP:1, DISPLACEMENT:30]` reports no displacement within 20 bars although it starts after one bar. | Med | 99 | Initialize elapsed time with the starting episode’s duration. Evaluate each following episode’s arrival before adding that episode’s duration; handle censoring separately at the observed endpoint. |

Need to see: None for the timing finding. `scripts/analysis/build_decision_atlas.py:244-265` constructs occupancy episodes with `entry_pos` and `bars = b - a + 1`, confirming that `bars` is the episode’s own duration.

High-issue pytest tests: None. Example outcomes are derived by reading; runtime reproduction is **UNVERIFIED**.

## PACKET B-0320

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/probes/phase1_replay.py:72` | Calls `math.isnan(v)` without importing or defining `math`. Every input successfully converted to float raises `NameError`. | Convert positive trend bias to `LONG`, negative bias to `SHORT`, and zero/NaN to `None`, according to the function’s branches. | `_tb_to_long_short(1.0)` raises instead of returning `"LONG"`. The sample-acquisition caller invokes this helper at `scripts/analysis/phase1_resolver_replay_sample_acquisition.py:275`. | High | 100 | Add `import math` to this module. |

Need to see: No additional source needed for this finding. End-to-end replay execution and the inferred call-chain relationships are **UNVERIFIED**; no runtime validation was performed.

Proposed pytest for High issue 1; **not created or run—execution UNVERIFIED**:

```python
def test_trend_bias_direction_conversion():
    from research.probes.phase1_replay import _tb_to_long_short

    assert _tb_to_long_short(1.0) == "LONG"
    assert _tb_to_long_short(-1.0) == "SHORT"
    assert _tb_to_long_short(0.0) is None
    assert _tb_to_long_short(float("nan")) is None
```

## PACKET B-0321

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. Read the shared wrapper, horizon scorer, and cost model. The next-bar-open entry, horizon-close exit, ATR normalization, and TIMEOUT cost subtraction agree with the declared object. Excluding swap with `nights_held=0` is explicitly intentional in `scripts/analysis/sweep_structure_economic_probe.py:35-45`.

High-issue pytest tests: None.

All findings are based on file reading and search. No files were edited, created, or deleted; no tests or scripts were run. Runtime results remain **UNVERIFIED**.

STATUS: DONE

checked: 2026-10-26
