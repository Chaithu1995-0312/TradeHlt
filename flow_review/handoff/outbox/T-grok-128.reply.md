reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET A-0057

Verified by reading source. Execution, production impact, and proposed test results are **UNVERIFIED**. No files were changed; no tests or scripts were run.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/rr/rr_dataset_builder.py:291` | Pairs retained feature rows with the last N trades, assuming every removed row belonged to a prefix. `FeaturePipeline.finalize()` drops NaNs anywhere and resets the index (`feature_pipeline.py:1482`). An interior deletion therefore shifts labels onto other bars. | Preserve each retained row’s trade identity when assigning targets. | Pipeline retains trade rows `[1, 3, 4, …]` after dropping row 2; tail slicing instead assigns labels from `[2, 3, 4, …]`. | High | 100 | Carry an immutable source-row ID through the pipeline and join targets on that ID. |
| 2 | `src/features/schema_validator.py:56` | Rejects nonfinite values only when they are Python `float` instances; accepts strings and other nonnumeric values. `extract_features()` subsequently returns those values unchanged. | Enforce the documented finite numeric feature contract. | A canonical dictionary with `body_ratio="invalid"` passes validation and becomes a supposedly numeric model vector. | Med | 100 | Validate every value’s numeric type and finiteness; normalize accepted numeric scalars consistently. |

**Need to see:** None for these static findings. Their occurrence in existing datasets is **UNVERIFIED**.

**Proposed pytest for High issue 1 — not created or run; failure is UNVERIFIED:**

```python
def test_dataset_preserves_labels_after_interior_drop(monkeypatch):
    import pandas as pd
    from config_layer.rr import rr_dataset_builder as m

    n = max(24, m.MIN_SAMPLES + 2)
    trades = [
        {"rr_achieved": float(i + 1), "win": i % 2}
        for i in range(n)
    ]
    retained = [i for i in range(n) if i not in {0, n // 2}]
    frame = pd.DataFrame([
        {key: float(i + 1) for key in m.CANONICAL_FEATURES}
        for i in retained
    ])

    # Simulate valid pipeline output after prefix and interior deletions.
    monkeypatch.setattr(
        m, "_build_canonical_features_df",
        lambda trades, df=None: frame,
    )

    _, y_rr, y_win = m.build_dataset(trades)

    assert y_rr == [trades[i]["rr_achieved"] for i in retained]
    assert y_win == [trades[i]["win"] for i in retained]
```

**Disposition: CONFIRMED DEFECT**

## PACKET A-0058

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None outstanding for the supplied flow. The canonical-value validator issue is reported under A-0057 rather than duplicated here. Actual upstream input validity and runtime fallback frequency are **UNVERIFIED**.

**Pytest per High issue:** None; no High findings.

**Disposition: INSUFFICIENT EVIDENCE** for an additional defect beyond the excluded KNOWN item and the shared validator finding.

## PACKET A-0059

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/rr/rr_fusion.py:110` | Successful loading sets `_engine` and `_loaded` but leaves any previous `_load_error` intact. After recovery, `is_loaded` can be true while `load_error` still reports a missing or rejected model. | Clear the current load error after successful recovery, or explicitly distinguish historical failures from current status. | Construct with a missing path, then successfully reload a valid checkpoint; the original missing-file error remains exposed. | Low | 97 | Clear `_load_error` on successful load. |

**Need to see:** None for the state transition. Its effect on operational consumers is **UNVERIFIED**.

**Pytest per High issue:** None; no High findings.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0060

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/rr/rr_trained.py:431` | Converts checkpoint arrays without checking their mutual dimensions or scale denominators. A canonical-width weight vector can therefore load successfully despite incompatible auxiliary arrays; prediction later indexes those arrays or divides by zero. | Reject structurally unusable checkpoints during loading, before the fusion layer declares them loaded. | Canonical-width `ridge_w`, but `scale_mu=[]` or a zero in `scale_sigma`; construction succeeds, prediction subsequently fails. | Med | 100 | Check every vector and matrix shape, finite coefficients, and positive scale denominators before accepting the state. |

**Need to see:** None for constructor acceptance. Malformed checkpoints occurring in production are **UNVERIFIED**.

The omitted `NanoInferenceEngine.load()` was inspected: it reads JSON and calls `cls(state)`, adding no structural validation. The optional `zero_indices` default is explicitly documented as backward compatibility and is not reported as a config-default defect.

**Pytest per High issue:** None; no High findings.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0061

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/rr/rr_trained.py:487` | Checks feature count but accepts nonfinite feature values. NaN can propagate into the likelihood calculation and produce `probability_of_win=NaN` with `status="success"`. | Reject nonfinite inference inputs before normalization and scoring. | A correctly sized vector containing `float("nan")`, with a valid checkpoint and the declared percentile gate: NaN distance does not satisfy the bypass comparison; class likelihoods become NaN. | Med | 100 | Validate all feature values as finite before inference; reject nonfinite calculated outputs as well. |

**Need to see:** Whether any real caller supplies nonfinite values is **UNVERIFIED**. This finding concerns direct `predict()` behavior and does not establish that invalid values reach production decisions.

**Stale excerpt:** Packet line 530 uses literal `3.0`. Current source at `rr_trained.py:532` uses `_ML_RR_SCALE`, read from production config. No hardcoded-scale finding is reported.

**Pytest per High issue:** None; no High findings.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0062

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/rr/rr_trained.py:258` | Stores `log(prior_c)` in every feature’s Gaussian constant. Inference sums these constants across features (`:524`), counting the prior N_FEATURES times. LOOCV instead adds the prior once (`:368`), so its reported probabilities evaluate a different classifier. | Add each class prior once per observation in both training/inference and validation. | Identical feature distributions in both classes, with 75% wins: the classifier should return 0.75, but inference uses prior odds `3 ** N_FEATURES`, pushing the probability toward 1. | High | 100 | Store class log-priors separately and add once; share the likelihood calculation with LOOCV. |
| 2 | `src/config_layer/rr/rr_trained.py:283` | Counts every post-replacement standard deviation equal to 1 as a constant column. This also counts genuinely varying columns whose original standard deviation was exactly 1. | Identify constant columns before replacing zero standard deviations. | One column alternates −1 and +1; all others are constant. Every resulting scale equals 1, so metadata declares `effective_dof=0` despite one varying column. | Med | 100 | Preserve the original zero-variance mask and derive the metadata from that mask. |

**Need to see:** None for these mathematical discrepancies. Their effects on existing trained artifacts and production decisions are **UNVERIFIED**.

**Stale excerpt:** The packet’s literal `n_buckets=10` has been replaced by `_CALIBRATION_BUCKETS` in current source at `rr_trained.py:382`.

**Proposed pytest for High issue 1 — not created or run; failure is UNVERIFIED:**

```python
def test_classifier_counts_class_prior_once(monkeypatch):
    import pytest
    from config_layer.rr import rr_trained as m

    n = max(8, 4 * ((m.MIN_SAMPLES + 3) // 4))
    X = [[0.0] * m.N_FEATURES for _ in range(n)]
    y_rr = [float(i) for i in range(n)]
    y_win = [1] * (3 * n // 4) + [0] * (n // 4)

    trainer = m.RRPatternTrainer()
    state = trainer.train(X, y_rr, y_win)
    engine = m.NanoInferenceEngine(state)

    # Isolate classifier probability from confidence-gate policy.
    monkeypatch.setattr(m, "_confidence_bypass", lambda *args: False)

    result = engine.predict(
        [0.0] * m.N_FEATURES,
        ema_momentum_kernel_score=1.0,
        gaussian_p_win=0.5,
    )

    assert result["probability_of_win"] == pytest.approx(0.75)
```

**Disposition: CONFIRMED DEFECT**

STATUS: DONE
checked: 2026-10-26
