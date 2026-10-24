I'll read the handoff and follow it exactly, using only file reads and search. No edits and no commands.The batch has six packets. I'll read the source each packet depends on and judge only what that code actually does.Reviewed all six packets in `flow_review/packets/B_batch07.md` from source. No shell, pytest, or file writes. Behaviour below is from the files; the example outcomes were not executed (UNVERIFIED).

## PACKET B-0025

no findings

Need to see: none. Alias tables, `require_unique_ohlcv_headers`, `require_ohlcv_columns`, and `CandleLoader.stream` match this resolver: case-insensitive aliases, duplicate headers raise, a split `date`+`time` pair counts as `timestamp`, and a lone `time` column does not.

No High issues.

## PACKET B-0028

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/xauusd_phase1_candidate.py:193-197` | Compares the raw posix string to `data/mt5/XAUUSD_M15.csv`, or returns true when that string ends with `/data/mt5/XAUUSD_M15.csv`. `.` and `..` are left in place. | Return true only when the path's normalized segments are exactly the frozen relative path, or those segments are a suffix of an absolute path. | `elsewhere/data/mt5/XAUUSD_M15.csv` returns true. `data/mt5/./XAUUSD_M15.csv` returns false. UNVERIFIED (not executed). | Med | 86 | `posixpath.normpath`, then accept exact equality or a component-wise suffix of `("data","mt5","XAUUSD_M15.csv")`. |

`authority_status_note` matches the frozen JSON (status, path, sha256, start, end). It is a label, not the hash/row gate. `require_phase1_frozen_candidate` / `verify_phase1_frozen_candidate` are the gates the module docstring names. Grep of `*.py` shows `is_phase1_candidate_path` has no caller; the three named scripts call `authority_status_note` and the guard, not this predicate.

Need to see: none.

No High issues.

## PACKET B-0127

no findings

Need to see: none. `CheckResult` is a status dataclass (`status`, `layer`, `reasons`, `record`, `preserved`). `read` loads bound blobs and returns `UNIDENTIFIED` when a named digest is missing, then calls `identity_check`. L0/L1/L2/L3 occupancy fail closed without their snapshot bytes. L4/L5 have no declaration snapshot in `PHYSICAL_STORAGE_ARCHITECTURE.md` §4.5–4.6, so an empty binding there is not a missing Class A blob. `get_snapshot` does not rehash the address; the check compares blob bytes to the record hash for the layers that have one.

No High issues.

## PACKET B-0256

no findings

Need to see: none. `_norm_terminal` maps `TP*` / `SL*` / `TIMEOUT|EXPIRED` and raises on anything else. Equal terminals become `BOTH_*`. The only off-diagonal members of the frozen six are `JOINT_STATE_SL_TP`, `JOINT_STATE_TP_SL`, and `JOINT_STATE_SL_TIMEOUT`. `joint_state_id("TP","TIMEOUT")` raises. That is the census rule (do not invent a seventh state), and `tests/research/test_trade_lifecycle_engine_v0.py` encodes that raise. UNVERIFIED (test not run).

No High issues.

## PACKET B-0253

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/measurement/mt00.py:590` | Returns process status 0 for every verdict other than `FAIL`. `_verdict` maps any `INCONCLUSIVE` probe to `PARTIAL` (`mt00.py:118-119`). | A non-PASS verdict must not exit 0. The module text says an `INCONCLUSIVE` probe downgrades the run to `PARTIAL` and must not be rendered as a pass. | One probe `INCONCLUSIVE`, none `FAIL`: `report.verdict` is `PARTIAL`, stdout shows `PARTIAL`, `main` returns 0. UNVERIFIED (not executed). | Med | 88 | Return 0 only when `report.verdict == V_PASS`; return non-zero for `PARTIAL` and `FAIL`. |

`Mt00Report.as_dict` keeps `economic_claims_allowed: False`. `seal_verdict(verdict, "UNRUN")` stays false because `UNRUN` is not `COMPLETE`.

Need to see: none. `Probe.as_dict`, `failing`, and `inconclusive` filter on `FAIL` / `INCONCLUSIVE` only.

No High issues.

## PACKET B-0251

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/measurement/forward_walk.py:177-180` and `:223-232` | On `exit_model="trailing"`, the bar high updates `trail_stop` before the hit test. If that update moves the stop to or through TP, the same bar's low is booked as `TP_HIT`. | SL wins when one bar touches both the current trailing stop and TP, unless the stop was already past TP before this bar. | Long entry 100, atr 10, sl mult 1, tp mult 1 (stop 90, TP 110), `trail_mult=0.5`. Bar index 1 high 106 low 104 arms the trail at 101. Bar index 2 high 116 low 100: pre-bar stop 101 is touched, but the code ratchets to 111 and returns `TP_HIT` (+1R). UNVERIFIED (not executed). | High | 78 | Snapshot `trail_stop` before the ratchet. Apply `trail_past_tp` to that previous stop. Ratchet only after the bar is not an exit. |
| 2 | `src/research/measurement/forward_walk.py:91` (called from `forward_walk` at `:144`) | `risk_distance <= 0` does not catch NaN (`NaN <= 0` is false). The walk continues and can emit `TIMEOUT` with NaN R. | Reject a non-finite risk the same way as a non-positive risk. | `atr=float("nan")`, `sl_atr_mult=1`, one later bar. UNVERIFIED (not executed). | Med | 90 | `if not math.isfinite(risk_distance) or risk_distance <= 0: raise ValueError`. Same guard in `horizon_excursion` (`:388`). |
| 3 | `src/research/measurement/forward_walk.py:72-77` | `model_gaps=True` raises only when `.open` is missing. A NaN open fails both gap comparisons and falls through to `stop ± stop_slippage`. | A non-finite open cannot support gap pricing; fail closed. | Long stop touch, `AdverseFill(stop_slippage=0.1, model_gaps=True)`, `bar.open=float("nan")`. Fill is `stop - 0.1`, not an error. UNVERIFIED (not executed). | Med | 82 | After `float(open_)`, raise if `open_` is not finite. |
| 4 | `src/research/clean_labels/builder.py:217-224` with `forward_walk.py:433` | `y_time_to_mfe` searches for `oc1.mfe`, which `_result` rounded to 6 decimal places, using a `1e-12` tolerance. | The bar that printed the MFE must be found. | Raw favourable move `1.0000006` rounds to `1.000001`. That bar's raw move is below `1.000001 - 1e-12`, so `_bars_to_mfe` returns `None`. UNVERIFIED (not executed). | Med | 85 | Pass the unrounded MFE, or compare with a tolerance of at least `5e-7`. |
| 5 | `src/research/clean_labels/builder.py:201-208` and `:437-440` | A missing `outcome` and `exit_reason` becomes `stream_y_tp1=0.0` and is counted in `agree_tp1_rate`. A missing `mfe` becomes `stream_y_survives_be=None` and is left out of the survives rate. | An absent stream label stays unknown and stays out of the agreement denominator, the same way a missing MFE does. | Record with no `outcome` / `exit_reason`, path `y_tp1=0`. It counts as agreement. UNVERIFIED (not executed). | Low | 74 | Use `None` for an empty stream outcome and skip those rows in `agree_tp1`. |
| 6 | `src/research/measurement/forward_walk.py:417-418` | `favorable_first` is true when `bars_to_first_1r <= first_adverse_05_bar`, so the same bar counts as +1R before −0.5R. | The docstring defines favorable-first as +1R before −0.5R. The same bar does not order those two prints. | One bar with favourable move `>= risk` and adverse move `<= -0.5 risk`. `favorable_first` is true. UNVERIFIED (not executed). | Low | 64 | Same-bar case is not `favorable_first` (`<` only), or report it as unobservable. |

F-076, F-082, and F-088 are not re-stated. Clean-label walks use `EXIT_MODEL = "intrabar_fixed"`, so finding 1 is on the trailing arm of `forward_walk`, not on that caller.

Need to see: none for the rows above. `Outcome` is the return dataclass; its fields are not what produces these branches.

High-issue test (should fail on current code; UNVERIFIED, not run):

```python
def test_trailing_same_bar_keeps_prebar_stop_sl_first():
    from datetime import datetime
    from research.contracts import Signal
    from research.measurement.forward_walk import forward_walk

    class Bar:
        def __init__(self, high, low, close, index):
            self.high, self.low, self.close, self.index = high, low, close, index

    sig = Signal(
        instrument="TEST", timestamp=datetime(2026, 1, 1), entry_index=0,
        direction="long", entry=100.0, sl_atr_mult=1.0, tp_atr_mult=1.0, atr=10.0,
    )
    bars = [
        Bar(106.0, 104.0, 105.0, 1),  # arms trail at 101; does not touch it
        Bar(116.0, 100.0, 115.0, 2),  # low hits 101; high would ratchet through TP 110
    ]
    out = forward_walk(sig, bars, exit_model="trailing", trail_mult=0.5)
    assert out.outcome == "SL_HIT"
```

STATUS: DONE
checked: 2026-10-24
