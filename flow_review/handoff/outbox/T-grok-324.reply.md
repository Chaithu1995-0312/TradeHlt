reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed and no tests or scripts were run. Findings below are based on source inspection; runtime reproduction and proposed test outcomes are **UNVERIFIED**.

## PACKET B-0328

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/provenance.py:216–223 | Writes through text-mode newline translation but hashes the original UTF-8 string. On Windows, multiline JSON can therefore have a different on-disk digest from `body_sha256`. | Make the manifest digest match the report bytes it identifies. | Windows: `write_report(out, "report", {"a": 1})`; indentation introduces newlines that can become CRLF on disk. | Med | 99 | Serialize once to bytes, write those bytes, and hash the same bytes; alternatively force LF explicitly. |

**Need to see:** None remaining for this finding. Actual on-disk reproduction is **UNVERIFIED**.

**High-issue pytest tests:** None required.

## PACKET B-0329

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/qualification.py:124–139 | Computes the observed difference using separate group sums, but permutation differences using `total - s`. Floating-point cancellation can make mathematically tied permutations compare below the observation, producing spurious significance. | Count tied permutation statistics as at least as extreme, consistently with the documented `>=` test. | `hyp_rrs=[0.1]`, `ctrl_rrs=[0.1, 0.1]`, `n_permutations=999`. Observed difference is zero; the reconstructed permutation difference is slightly negative for every draw, implying approximately `p=0.001` instead of `1.0`. | Med | 99 | Use numerically consistent statistics and a justified floating-point tolerance when comparing permutation statistics with the observation. |

The example is a static arithmetic derivation; execution is **UNVERIFIED**. Identical samples would still encounter the separate beats-control gate, so this finding does not establish an end-to-end false promotion.

**Need to see:** None. The provenance helpers, canonicalisation, and strict accessor were inspected.

**High-issue pytest tests:** None required.

## PACKET B-0330

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The inspected helpers follow the stated shared-driver semantics. Source inspection of parity tests does not establish that those tests pass.

**Need to see:** None. `EdgeAggregator.aggregate` and `_net_rrs` were inspected.

**High-issue pytest tests:** None required.

## PACKET B-0331

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/rc003_distinct_object/driver.py:393–399 | Computes S3 using a bootstrap difference of mean durations, after excluding events whose duration helper returns `None`. | Execute the frozen §5 S3 **log-rank** comparison, retaining censoring information where applicable. A mean-duration contrast is a different test. | Groups with different survival distributions or censored observations; the driver still emits a mean-difference CI as S3. | High | 100 | Mark the existing S3 result as a protocol deviation. Implement the declared survival comparison through an explicitly governed correction; preserve historical artifacts. |
| 2 | src/research/rc003_distinct_object/driver.py:148–151 | Swallows every resolver exception and substitutes `state=None`, silently excluding affected bars from population construction. | Distinguish a failed reconstruction from legitimate non-membership in either population. | `resolver.resolve(...)` raises on a magnitude-qualified bar; the run continues with altered membership and no recorded error. | Med | 100 | Fail the reconstruction with bar context, or record failures and make the run explicitly invalid. |
| 3 | src/research/rc003_distinct_object/driver.py:255–267 | Reports raw counts and counts of occupied blocks, but no power calculation or separately derived effective sample size. | Supply the measured effective sample size and resulting power required for every test by frozen §6; distinguish block counts from those quantities. | Multiple clustered events occupy each block; output exposes block counts but no calculation establishing effective sample size or power. | Med | 99 | Report the declared measurements with an explicit estimator and assumptions; otherwise mark them unavailable and qualify conclusions. |
| 4 | src/research/rc003_distinct_object/driver.py:445–465 | Records the active version and resolver hash but omits the production config hash from `run_manifest.json`. | Include the config hash required by frozen §11, binding the artifact to the config actually used during construction. | Two runs use different config contents under the same active version; the manifest cannot distinguish their config inputs. | Med | 100 | Capture the construction config’s identity and hash when loaded, then include that captured hash in the manifest. |

The degenerate S1 control and proximity mismatch are already declared in pre-registration §12 and are not repeated as new findings.

**Need to see:** No unresolved source dependency for these findings. Historical execution, frozen-prefix hash validity, numerical results, and actual statistical power remain **UNVERIFIED**.

**Proposed pytest for High issue 1 — not created or run:**

This test isolates the forbidden substitution of the proportion/mean bootstrap for S3.

```python
def test_s3_does_not_use_proportion_difference_bootstrap(tmp_path, monkeypatch):
    from research.rc003_distinct_object import driver as d

    bars = [
        d.Bar(0, "2026-01-01T00:00:00", 100, 106, 99, 105,
              "SWEEP", 1, 102, 90),
        d.Bar(1, "2026-01-01T00:15:00", 100, 106, 99, 105,
              "DISPLACEMENT", None, 102, 90),
    ]
    pop = d.Populations(
        bars=bars, violating=[0], continuation=[1], founding={0: 0},
        corpus_path="fixture.csv", corpus_sha256="0" * 64,
        n_raw=2, n_enriched=2,
    )

    monkeypatch.setattr(d, "frozen_prefix_sha256", lambda: d.PREREG_SHA256)
    monkeypatch.setattr(d, "build_populations", lambda *a, **k: pop)
    monkeypatch.setattr(d, "_duration_to_next_event", lambda *a, **k: 1)
    monkeypatch.setattr(d, "get_active_version", lambda: "fixture")
    monkeypatch.setattr(d, "_sha256_file", lambda *a: "0" * 64)

    def proportion_bootstrap(a, b, *, key, **kwargs):
        assert key != "rc003|S3_duration", (
            "Frozen S3 requires log-rank, not a bootstrap mean difference"
        )
        return {"crosses_zero": True}

    monkeypatch.setattr(d, "block_bootstrap_prop_diff", proportion_bootstrap)
    d.run_rc003("fixture.csv", tmp_path)
```

Expected current failure: the assertion when S3 calls `block_bootstrap_prop_diff`. **UNVERIFIED by execution.**

## PACKET B-0332

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/regime_conditioning.py:84–91 | Accepts a negative `lag_k`. The downstream lagged relabeler computes `entry_index - lag_k`, so a negative lag selects future labels. | Reject values incompatible with the declared stale-regime control before evaluation. | An otherwise complete regime configuration with `lag_k=-5` compares against the label five bars **after** entry. | Med | 99 | Validate the lag domain at construction, including direct dataclass construction, and reject negative values. |

This establishes behavior for a malformed configuration. Whether any stored or executed configuration contains such a value is **UNVERIFIED**.

**Need to see:** None for the stated path; `_lagged_relabeler` and its use in `evaluate_scope` were inspected.

**High-issue pytest tests:** None required.

## PACKET B-0333

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/regime_conditioning.py:366–376 | Includes only cells passing gates 1–6 in the BH family. Cells failing the raw significance gate disappear before the multiple-comparison correction. | Pay the full-grid correction required by pre-registration §2: BH across all real cells in the scope. | Three cells have p-values `0.04, 0.5, 0.5`; only the first passes gates 1–6. Filtered BH uses `m=1` and accepts it; full-family BH uses `m=3` and rejects it at `α=0.05`. | High | 100 | Preserve the complete declared family in BH; independently require gates 1–6 for final promotion. |
| 2 | src/research/regime_conditioning.py:405–410 | Counts harmful cells without a sample floor, while beneficial cells require `min_cell_samples`. Empty cells have expectancy zero and can therefore count as harmful. | Require adequate evidence symmetrically before harmful or beneficial cells influence the consumer verdict. | One adequately sampled cell has positive expectancy; the other two are empty. With unconditioned expectancy above `harmful_margin`, both empty cells count as harmful, potentially producing `REGIME_HARMFUL` despite no observed harmful cell. | Med | 100 | Exclude insufficient cells from both counts and treat an empty cell’s economic effect as unavailable. |

Issue 2 concerns **mixed sufficiency**, distinct from the already recorded all-insufficient guard in F-031.

**Need to see:** None for these findings. Historical verdict impact and test execution remain **UNVERIFIED**.

**Proposed pytest for High issue 1 — not created or run:**

Gate results are stubbed to isolate the cohort-correction behavior.

```python
def test_bh_keeps_cells_that_failed_individual_gates(monkeypatch):
    from research import qualification as q
    from research import regime_conditioning as r
    from research.costs import ZERO_COST

    qcfg = q.QualConfig(
        min_samples=1, expectancy_min=0.0, pf_min=1.0,
        oos_split=0.3, oos_retention_min=0.5,
        n_permutations=10, significance_alpha=0.05,
    )
    rcfg = r.RegimeConfig(
        atr_period=14, tercile_window=480, lag_k=1,
        min_cell_samples=1, harmful_margin=0.05,
        redundant_tol=0.05, null_relabelings=0,
    )

    def gate_result(report, *args):
        passed = report.hypothesis.endswith("|C")
        return q._GateState(
            report=report,
            is_report=report,
            oos_report=report,
            baseline_name="control",
            baseline_delta=1.0,
            oos_retention=1.0,
            p_value=0.04 if passed else 0.5,
            reject_reasons=[] if passed else ["FAILED_gate6_permutation"],
            passed_1_to_6=passed,
            insufficient=False,
        )

    monkeypatch.setattr(r, "evaluate_pre_bh", gate_result)

    result = r.evaluate_scope(
        {"toy": {"I": []}}, {}, {"I": []},
        qcfg, ZERO_COST, rcfg, ["I"],
    )
    cell = result["consumers"]["toy"]["cells"]["C"]
    assert cell["gate_verdict"] == "REJECT"
    assert any("gate7_bh" in reason for reason in cell["reject_reasons"])
```

Expected current failure: cell C receives `PROMOTE` because BH sees only its `p=0.04`. **UNVERIFIED by execution.**

---

SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: T-grok-324 / B_batch37 semantic review  
Decision/Output: Six packet replies delivered here; no filesystem changes or execution.  
Belief Update / ROI / Goal: Source inspection identifies measurement and provenance divergences; runtime impact remains unverified.  
Open Questions: Runtime reproduction and historical artifact impact.  
Next Step: Review findings before separately authorizing remediation.

Review disposition: **CONFIRMED DEFECT** by source inspection.

STATUS: DONE

checked: 2026-10-26
