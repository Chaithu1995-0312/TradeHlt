reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET B-0208

Read-only review: findings below are confirmed by source inspection. Example execution, actual dataset incidence, and test results are **UNVERIFIED**. No files were changed; no tests or scripts were run.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/queries.py:41 | `_finite_at` rejects NaN but accepts positive and negative infinity, allowing nonfinite values into means and percentiles. | Return only finite numeric observations. | `_finite_at([1.0, float("inf"), float("-inf")])` retains both infinities. | Med | 100 | Use `math.isfinite(x)` before appending. |
| 2 | src/research/evidence/queries.py:425 | Formats `rate` with `.4f` even when `_rate` returns `None` for an absent, empty, or entirely null column. This prevents the query from returning its evidence records. | Represent unavailable rates with an insufficient-evidence record. | `exit_research({"y_tp1": [1.0]})`: the absent 0.5R column produces `rate=None`, then numeric formatting raises `TypeError`. | Med | 100 | Handle `rate is None` explicitly in the finding text. |
| 3 | src/research/evidence/queries.py:315 | Reports spread `0.0` when fewer than two powered cells exist and assigns confidence using total input rows, including missing outcomes. | Distinguish an unmeasurable contrast from an observed zero spread. | `{"y_tp1": [None]*1000, "features.session": ["London"]*1000}` produces no cells but a zero spread with `POSSIBLE` confidence. | Med | 99 | Return `effect_size=None` and `INSUFFICIENT` unless at least two adequately observed cells exist. |
| 4 | src/research/evidence/queries.py:385 | Uses all rows as the denominator and confidence basis even when required labels are entirely null; unavailable observations become an apparently measured zero rate. | Distinguish missing measurements from observed absence of the event. | Forty rows with `y_tp1=0`, `y_mfe_r=None`, and `y_reached_1r_horizon=None` produce rate `0.0` and `CERTAIN` confidence. | Med | 99 | Track evaluable rows and missingness; report insufficient evidence when no row can establish the event. |

**Need to see:** None for these control-flow findings. Actual affected records and runtime reproduction remain **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues identified.

**Disposition:** CONFIRMED DEFECT.

## PACKET B-0209

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/queries.py:122 | Silently overwrites duplicate clean-label identities; duplicate opportunity identities are emitted repeatedly. The declared 1:1 join is therefore not enforced. | Reject duplicate identities before joining, or apply an explicitly established duplicate policy. | Two label rows with the same `(decision_ts, instrument, side)` but opposite `y_tp1` values: whichever appears last supplies the outcome. Duplicating an opportunity duplicates its joined evidence. | Med | 100 | Check uniqueness on both inputs before constructing the lookup or output. |
| 2 | src/research/evidence/catalog.py:153 | Missing identity components become empty strings, so unrelated incomplete records can match. `assert_join` checks surface compatibility, not row identity completeness. | Require complete identities before treating rows as the same opportunity. | `join_ledger([{"entry": 100}], [{"y_tp1": 1}])` matches both records using `("", "", "")`. | Med | 100 | Reject or explicitly quarantine records missing timestamp, instrument, or side. |

**Need to see:** None for these findings; `assert_join` and `flatten_row` were read. Duplicate or incomplete identities in the actual exemplar files are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues identified.

**Disposition:** CONFIRMED DEFECT.

## PACKET B-0210

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/queries.py:594 | Substitutes zero for the mean of an empty comparison group, fabricating a present-minus-absent contrast. Total sample size can then give that contrast `LIKELY` confidence. | Require observations in both groups before reporting a contrast. | `y_tp1=[1]*1000`, `features.sweep_detected=[1]*1000`: no absent observations exist, yet delta is `+1.0` with `LIKELY` confidence. | Med | 100 | Return an unavailable contrast and `INSUFFICIENT` confidence when either group is empty. Preserve the actual group counts. |
| 2 | src/research/evidence/atlases.py:177 | Every row not identified as captured enters a missed-TP ladder category, including rows with missing outcomes. Missing excursion labels also act like observed non-hits. | Keep unknown outcomes and unknown excursion levels distinct from established misses. | `y_tp1=[None]`, `y_reached_0_5r=[1]`, `y_reached_1r_horizon=[1]`, `y_reached_2r_horizon=[0]` increments `leak_reached_1_not_2` without an observed TP miss. | Med | 100 | Require an observed miss before assigning leakage; add an unknown category or exclude incomplete rows with explicit counts. |
| 3 | src/research/evidence/atlases.py:281 | Unconditionally formats the top cell’s timing and TP means as numbers, although `_value_bundle` returns `None` when those measurements are absent. | Return available value components while identifying missing components. | Thirty rows with session `"London"`, `y_mfe_r=1.0`, and `y_tp1=0`, without `y_time_to_mfe`: the top-cell summary attempts to format `None` with `.3f`. | Med | 100 | Format optional components conditionally; retain missingness in the record. |
| 4 | src/research/evidence/atlases.py:75 | Maps NaN binary flags to `"absent"` because `NaN > 0` is false. | Preserve an unavailable flag as unknown rather than asserting absence. | `_flag_level("sweep_detected", float("nan"))` returns `"absent"`, pooling missing observations with observed zero flags. | Med | 100 | Check finiteness before classification and use an explicit unknown level or exclusion count. |

**Need to see:** None for these findings; `_value_bundle`, numeric helpers, confidence helpers, and `EvidenceRecord` were read. Runtime reproduction and actual dataset incidence are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues identified.

**Disposition:** CONFIRMED DEFECT.

## PACKET B-0211

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | src/research/evidence/records.py:32 | Validates confidence and research-only authority, then attaches default caveats and deduplicates supplied caveats. | Matches the established constructor behavior. | None identified. | — | — | No findings. |

**Need to see:** None. The dataclass fields, constants, default caveats, and `to_dict` were read. Runtime and test results are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues identified.

## PACKET B-0212

KNOWN item F-093 is excluded.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/rnet_overlay.py:42 | Rejects only `None` outcomes, admitting NaN and infinity despite the frozen finite-`y_R_net` inclusion rule. Invalid deltas can reach `verdict`; the shared `_sign` maps NaN to zero. | Admit only finite outcomes and refuse a diagnostic verdict for nonfinite deltas. | Train and holdout each containing 30 agreeing NaN outcomes and 30 disagreeing finite outcomes produce NaN deltas; both signs become zero and satisfy `DIAGNOSTIC_PASS`. | Med | 100 | Filter with `math.isfinite` during unit construction and explicitly reject nonfinite verdict inputs. |
| 2 | src/research/evidence/rnet_overlay.py:46 | Retains zero-trend rows because it skips only `tb is None`. `overlay` later excludes their `agree=None` rows, but `n_units`, split counts, and the population fingerprint still include them. | Apply the frozen population rule—trend bias in `{+1,-1}`—consistently to measurements and population artifacts. | A finite outcome with trend bias `0` appears in `unit_rows` and population counts but contributes to neither overlay cell. | Med | 100 | Exclude zero-trend rows before splitting and fingerprinting; record excluded counts separately if needed. |

**Need to see:** None for these findings. The frozen object, measurement contract, `_as_float_y`, `_tb_sign`, `_agree`, `_sign`, and split logic were read. Actual artifact contamination and runtime results are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues identified.

**Disposition:** CONFIRMED DEFECT.

## PACKET B-0213

KNOWN item F-096 is excluded.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/visual_crt_prior.py:134 | Drops only `None`, counting NaN and infinity as observations. NaN contrasts reach `verdict`, where the shared `_sign` treats them as zero and can declare a diagnostic pass. | Count finite measurements and reject undefined contrasts. | For both train and holdout, supply 30 agreeing rows with `y_mfe_r=NaN` and 30 disagreeing rows with `y_mfe_r=1`. Both contrasts become NaN and the gate can return `DIAGNOSTIC_PASS`. | Med | 100 | Filter nonfinite measurements and require finite contrasts before comparing signs. |
| 2 | src/research/evidence/visual_crt_prior.py:132 | Arm T selects rows solely by availability of `y_time_to_mfe`, allowing entries with missing MFE into its population. Source inspection confirms `unit_rows` can pass such entries through. | Apply the frozen common unit rule—finite `y_mfe_r`—before evaluating either prior arm; then drop null timing measurements for Arm T. | A row with `agree=True`, `y_mfe_r=None`, and `y_time_to_mfe=5` contributes to Arm T despite failing the declared unit inclusion rule. | Med | 99 | Enforce common population eligibility before the S/T gates, then apply each arm’s measurement filter. |

**Need to see:** None for these findings. The frozen object, measurement contract, upstream row construction, and `_sign` were read. Runtime reproduction, affected entry counts, and effects on recorded conclusions are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues identified.

**Disposition:** CONFIRMED DEFECT.

STATUS: DONE
checked: 2026-10-26
