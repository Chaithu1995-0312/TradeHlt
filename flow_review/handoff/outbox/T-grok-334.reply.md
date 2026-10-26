reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings are based on source inspection; execution results and corpus-level impact are **UNVERIFIED**. Proposed tests below are unrun.

## PACKET B-0391

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. The census producer supplies the numeric percentage and matrix fields consumed by the renderer, including for an empty census.

High-issue pytest tests: None.

## PACKET B-0392

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/collect_trade_opened_features.py:221–226` | Calls `int(crt_dir.value)`. Actual enum values are `"LONG"` and `"SHORT"`; conversion fails, the exception is swallowed, and snapshots omit all three direction fields. | Preserve CRT direction as `1` or `-1`, matching BacktestRunner’s feature map. | A qualifying TRADE_OPENED with `engine.state.direction = Direction.LONG` produces `direction=None` instead of `1`. | Med | 100 | Use the canonical direction conversion used by BacktestRunner; avoid silently discarding valid enum values. |
| 2 | `src/research/zone_mapping/collect_trade_opened_features.py:228–237` | Appends a sample before checking the sample limit. | Return no samples when `max_samples=0`, or explicitly reject a nonpositive limit before processing. | `max_samples=0` with at least one qualifying open returns one sample, violating “up to max_samples.” | Low | 100 | Validate the limit or return early before collecting samples. |

Direction evidence: `src/config_layer/state_identity.py:79–83` defines string-valued directions; `src/runtime/backtest_v2.py:2469–2478` explicitly maps them to signed integers.

Need to see:

- **DOCUMENTATION GAP:** `use_prod_crt_config` documents distinct production and router configurations, but both branches now perform the same production load and hardening (`:156–159`, `:73–82`). The helper’s EPIC-84 comment explicitly describes this migration. Clarify the flag’s intended current contract before treating the identical branches as a configuration defect.
- Actual sample counts and downstream effects: **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET B-0393

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see:

- **DOCUMENTATION GAP:** Confirm the boundary convention for entry events. Lines `279–283` and `297–301` count the first observation as an entry, consistent with the local comments and rendered “first bar of run” headings. The module description instead describes observed state/zone changes. Whether the initial, potentially left-censored run should count is not specified consistently; this is not asserted as a bug.

High-issue pytest tests: None.

## PACKET B-0394

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/displacement_zone_event_study.py:165–171` | Reports the upper middle observation as `median_lag` for even sample counts. | Average the two middle observations when the count is even. | Two qualifying events with first-entry lags `[-2, 2]` produce `median_lag=2`, although the median is `0`. The Markdown table consequently suggests an after-event median. | Med | 100 | Use `statistics.median`, or explicitly average both middle values for even counts. |

Need to see: None for this finding. `_summary`, `_hist`, event detection, and `_zone_at` were inspected. Existing artifact values and their impact are **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET B-0395

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/gaussian_delta_gap_eval.py:323–325` | Includes cutoff ties in both groups when the lower and upper tercile edges coincide, then reports an ordinary top-minus-bottom contrast. | Detect collapsed edges and explicitly identify a degenerate comparison, or use a preregistered rule that produces disjoint groups. | `deltas=[0,0,0]`, `net_rs=[-1,1,2]`, `edges=(0,0)` assigns every observation to both groups and reports a zero contrast despite there being no distinct top and bottom terciles. | Med | 95 | Return an explicit degenerate/insufficient status for coincident edges; specify any alternative tie policy before using it for claims. |

Need to see:

- A frozen tie policy for terciles. The preregistration specifies tercile comparisons but does not define how coincident cutoffs should be handled.
- Frequency of collapsed edges in actual IS delta distributions or baseline scores: **UNVERIFIED**.
- The preregistration describes IS permutation calibration, while the inspected caller supplies OOS arrays. That discrepancy belongs to `evaluate_stratum`, outside this packet’s reviewed functions; shuffling the outcome rather than the predictor alone is not reported as a defect.

High-issue pytest tests: None.

## PACKET B-0396

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/gaussian_delta_gap_eval.py:464–479` | Applies BH to the supplied instrument’s residual tests. The caller invokes it separately per instrument, and the all-majors CLI only collects already-decided verdicts. | Apply correction over the preregistered primary stratum × primary instrument family before assigning primary claims. | Four instruments contribute eight residual p-values each. One p-value is `0.01`; the other 31 are `0.9`. It passes its instrument-local family of eight at q=0.10, but fails the cohort family of 32. With positive tercile lift, the current code can incorrectly label the cell informative. | High | 99 | Gather eligible cells across the primary cohort, use `(instrument, stratum, test)` identities, apply BH once, then attach claims. |
| 2 | `src/research/zone_mapping/gaussian_delta_gap_eval.py:486–511` | Checks only `insufficient`, ignoring a producer result whose `verdict` is `"INSUFFICIENT"`. | Preserve the producer’s insufficient status and exclude that cell from claim evaluation. | `evaluate_stratum` with `n_oos=100`, `n_is=9` returns `verdict="INSUFFICIENT"` but `insufficient=False`; this function assigns `NULL_CELL` and can return `H0_UPHELD_NULL`. | Med | 100 | Make the producer’s insufficiency flag cover every early insufficient return, and reject inconsistent status combinations at the claim boundary. |

Finding 1 is grounded in preregistration §6.1 (`docs/research-readiness/h-gauss-delta-001-preregistration.md:204–205`), the per-instrument call at `gaussian_delta_gap_eval.py:591`, and the navigational-only all-majors rollup in `scripts/research/build_gaussian_delta_gap_eval.py`.

Need to see:

- Actual cohort p-values and whether any recorded claim changes under joint correction: **UNVERIFIED**.
- Whether the low-IS/high-OOS combination occurs in collected corpora after outcome filtering: **UNVERIFIED**. The producer/consumer status inconsistency is visible directly in the source.

Proposed pytest for High issue 1. This reproduces the inspected per-instrument gating pattern and asserts the required cohort-level outcome. Expected failure is derived from source; execution is **UNVERIFIED**.

```python
def test_primary_claims_respect_cross_instrument_bh_family():
    from research.zone_mapping.gaussian_delta_gap_eval import (
        PRIMARY_STRATA,
        _apply_bh_and_claims,
    )

    cohorts = []
    for instrument_index in range(4):
        cells = []
        for stratum_index, sid in enumerate(PRIMARY_STRATA):
            p_h = (
                0.01
                if instrument_index == 0 and stratum_index == 0
                else 0.9
            )
            cells.append({
                "stratum": sid,
                "primary": True,
                "insufficient": False,
                "tests": {
                    "T-SP-RES-H": {"p_perm": p_h},
                    "T-SP-RES-ML": {"p_perm": 0.9},
                },
                "provisional": {
                    "terc_d_positive": True,
                    "top_delta_e_positive": False,
                    "beats_h_top": False,
                    "beats_ml_top": False,
                },
            })
        cohorts.append(cells)

    # Mirrors evaluate_instrument: gate each instrument separately.
    for cells in cohorts:
        _apply_bh_and_claims(cells)

    # Across 32 tests, the smallest p=.01 exceeds .10/32.
    # Every remaining p=.9 also exceeds its BH threshold.
    assert all(
        cell["claim"] == "NULL_CELL"
        for cells in cohorts
        for cell in cells
    )
```

STATUS: DONE

checked: 2026-10-26
