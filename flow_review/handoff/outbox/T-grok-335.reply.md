reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET B-0397

Source review only. No files were changed and no tests or scripts were run. Proposed tests below are unexecuted; their expected failures are **UNVERIFIED**.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/gaussian_delta_gap_eval.py:551` | Counts only `ml_gaussian_fallback` as ML failure. Other failure reasons returning constant 0.5 pass readiness and enter evaluation. | Enforce preregistration §5: reject unavailable or schema-invalid ML scores instead of treating them as model observations. | All bars have `ml_reason="ml_gaussian_schema_extract_failed"` and ML score 0.5: reported fallback rate is zero and `skipped=False`. `MLGaussianEngine.compute` explicitly emits this reason on extraction failure. | High | 99 | Define successful ML readiness explicitly; count schema extraction, unresolved schema and dimension mismatch failures as invalid observations. |
| 2 | `src/research/zone_mapping/gaussian_delta_gap_eval.py:391` | Computes permutation p-values entirely from OOS vectors; no IS permutation calibration or sensitivity result is produced. | Implement the frozen IS-null calibration described in preregistration §§5–6.1, while reporting OOS statistics separately. | IS has no association but OOS has a strong association: the returned `p_perm` reflects OOS permutations alone. | Med | 99 | Separate IS permutation results from OOS point estimates and name both explicitly. |
| 3 | `src/research/zone_mapping/gaussian_delta_gap_eval.py:435` | Reports only Spearman statistics for the absolute-delta baseline. | Preregistration §6.2 requires both Spearman and tercile lift for the absolute-delta baseline in every evaluated cell. | Any sufficiently populated cell: `baseline_abs_delta` lacks a tercile result. | Med | 100 | Add the required absolute-delta tercile economics. |
| 4 | `src/research/zone_mapping/gaussian_delta_gap_eval.py:366` | Sets `insufficient` from OOS size alone, then returns `verdict="INSUFFICIENT"` when IS size is below 10. The rollup reads the false flag and can label that cell `NULL_CELL`. | Keep insufficiency status consistent whenever evaluation cannot proceed. | Nine IS rows and 100 OOS rows produce `verdict="INSUFFICIENT"` with `insufficient=False`. | Med | 100 | Include the IS-size condition in the flag used by the rollup. |

**Need to see**

- Protocol adjudication of the BH family: preregistration §6.1 and its machine twin list four primary tests across instruments; `_apply_bh_and_claims` uses only residual tests within one instrument. That helper is outside this packet’s reviewed functions.
- Clarification of the intended temporal boundary: boundary thresholds use the global directional population’s split, while each stratum receives a separate split. Whether those distinct cutoffs are authorized is **UNVERIFIED**.
- Runtime incidence and existing test outcomes are **UNVERIFIED**.

**Proposed pytest for High issue 1 — unexecuted; expected failure UNVERIFIED:**

```python
import pytest
from types import SimpleNamespace

from research.zone_mapping.gaussian_delta_gap_eval import evaluate_instrument


@pytest.mark.parametrize("reason", [
    "ml_gaussian_no_resolved_schema",
    "ml_gaussian_schema_extract_failed",
    "ml_gaussian_dim_mismatch",
])
def test_schema_failure_scores_do_not_pass_ml_readiness(reason):
    bar = SimpleNamespace(
        ml_reason=reason,
        direction=0,
        atr_price=0.0,
        is_rare_zone=False,
        is_rare_entry=False,
        crt_state="RANGE",
    )
    report = evaluate_instrument(
        [bar] * 500, [], instrument="BNBUSDT"
    )
    assert report["skipped"] is True
```

Disposition: **CONFIRMED DEFECT**.

## PACKET B-0398

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/gaussian_family_shadow_eval.py:223` | Overwrites process-wide `GAUSSIAN_INSTRUMENT` without restoring it. `MLGaussianEngine` gives this environment value precedence over its config instrument. | Keep instrument selection scoped to this collection so subsequent model loads use their requested instrument. | Collect BNBUSDT, then construct an ML engine configured for ETHUSDT in the same process: its lookup still prefers BNBUSDT. Concurrent collections can also overwrite each other’s selection. | Med | 99 | Pass instrument explicitly through model loading and avoid process-wide mutation; restoration alone does not solve concurrent access. |

**Need to see**

- Actual same-process or concurrent invocation frequency is **UNVERIFIED**.
- No additional source dependency is needed to establish the environment-precedence conflict.
- No High issues; no pytest proposal required.

Disposition: **CONFIRMED DEFECT**.

## PACKET B-0399

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/gaussian_family_shadow_eval.py:596` | Applies stride using each already-filtered subset’s local enumeration. Consequently, subset outcomes are sampled from different original bars than the sampled base. | Preserve the fixed candidate population when applying an economic sampling stride, so subset comparisons use the same sampled observations. | Candidates A–D; only B, C and D pass H; stride=2. Base evaluates A and C, while H-pass evaluates B and D. C disappears from H-pass despite satisfying its filter. | Med | 98 | Select the strided candidate population before subset filtering, or carry stable candidate indices into `_econ_stats`. |

**Need to see**

- Whether any consumed report used `econ_stride>1` is **UNVERIFIED**. The default stride of 1 does not exhibit this problem.
- `forward_walk` and `CostModel.net_rr` were read; the shown ATR-risk and cost conversion agrees with those helpers.
- No High issues; no pytest proposal required.

Disposition: **CONFIRMED DEFECT**.

## PACKET B-0400

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/gaussian_family_shadow_eval.py:507` | Treats every unrecognized candidate mode as `sweep_or_rare_entry`, while the report retains the unrecognized requested mode. | Reject unsupported modes so the report identifies the population actually measured. | `candidate_mode="swep"` silently measures SWEEP-or-rare-entry bars and labels the report `swep`. | Med | 100 | Validate mode against the supported closed set before iterating. |
| 2 | `src/research/zone_mapping/gaussian_family_shadow_eval.py:854` | Echoes the supplied `rare_zones` into report metadata, but rare-zone filters use precomputed bar flags without checking that they match that supplied set. | Ensure the declared rare-zone set agrees with the population used for context and candidate filtering. | Bars collected with `zone_1` marked rare, then evaluated with `rare_zones=("zone_9",)`: zone_1 bars remain in rare contexts while metadata declares zone_9. | Med | 98 | Carry collection provenance with the bars and validate agreement, or recompute flags consistently from the supplied definition and ordered history. |

**Need to see**

- Actual callers passing custom rare-zone definitions or invalid modes are **UNVERIFIED**.
- No High issues; no pytest proposal required.

Disposition: **CONFIRMED DEFECT**.

## PACKET B-0401

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see**

- None for the supplied functions. The config dataclass, strict accessor and delegated row mapper were read.
- Runtime score parity and test outcomes are **UNVERIFIED**.
- No High issues; no pytest proposal required.

Disposition: **INSUFFICIENT EVIDENCE** to establish a defect in this packet.

## PACKET B-0402

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/boundary_hypothesis_eval.py:101` | Assigns zero hit rate to empty bins, then includes those artificial observations in the correlation. Tied features can therefore produce affirmative boundary support without any feature variation. | Treat empty-bin rates as undefined and decline directional hypothesis support when the feature has no usable variation. | 100 labels with identical margin 0.5 and 50 positives: all observations occupy bin 0. Rates become `[0.5,0,0,0,0]`, giving correlation approximately −0.707 and boundary support `True`. | High | 100 | Exclude empty bins from association calculations and require sufficient populated bins and distinct feature values before claiming support. |
| 2 | `src/research/zone_mapping/historical_zone_mapper.py:118` | Subtracts an unrounded second score from the rounded best score returned by `BitNetZoneGate.check`. | Calculate top-two margin from scores with consistent precision. | Actual top scores `[0.800049, 0.800048]`; returned best score is rounded to `0.8000`. Mapper reports margin `−0.000048` instead of approximately `0.000001`. | Med | 100 | Use `tops[0] - tops[1]` when both are available; round only exported display values. |
| 3 | `src/research/zone_mapping/historical_zone_mapper.py:123` | Substitutes zero for the second score when fewer than two scores exist, presenting the result as a measured competitive-zone margin. | Distinguish an unavailable top-two margin from an actual second similarity of zero. | `top_k=1` with several registry zones: actual similarities 0.8 and 0.79 yield reported margin 0.8 rather than 0.01. | Med | 99 | Obtain two scores independently of aggregation top-k, or mark the margin unavailable and exclude it from boundary inference. |

**Need to see**

- Runtime prevalence of tied scores, missing second scores and affected boundary reports is **UNVERIFIED**.
- The end-of-series policy for forward labels needs an explicit contract: the evaluator currently assigns negatives to trailing bars without requiring a complete `forward_K` observation window. Whether partial-window negatives are intended is **UNVERIFIED**.
- The shared scorer and `BitNetZoneGate.check` were read to verify score ordering, rounding and top-k truncation.

**Proposed pytest for High issue 1 — unexecuted; expected failure UNVERIFIED:**

```python
from research.zone_mapping.crt_zone_crosstab import BarJointLabel
from research.zone_mapping.boundary_hypothesis_eval import (
    evaluate_boundary_hypothesis,
)


def test_constant_margin_cannot_support_boundary_hypothesis():
    labels = [
        BarJointLabel(
            timestamp=str(i),
            candle_index=i,
            crt_state="DISPLACEMENT" if i % 2 else "RANGE",
            zone_id="zone_1",
            cluster_score=0.5,
            passed=True,
            crt_action="",
            margin_best_second=0.5,
        )
        for i in range(100)
    ]
    report = evaluate_boundary_hypothesis(labels, contexts=("ALL",))
    support = report["by_context"]["ALL"]["hypothesis_support"]
    assert support["boundary_hyp_supported_for_state"] is False
```

Disposition: **CONFIRMED DEFECT**.

STATUS: DONE

checked: 2026-10-26
