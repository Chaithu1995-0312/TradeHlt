reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed for all six packets. No files were changed; no tests or scripts were run. Findings below follow from source inspection. Effects on recorded research results are **UNVERIFIED**.

## PACKET B-0202

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/context_attribution.py:254 | Joins labels to snapshots solely through `_pos == bar_index`. `load_snapshot` validates the snapshot’s corpus, but neither `unit_rows` nor `run` validates the labels’ corpus or checks their timestamps against the snapshot. | Establish that both inputs describe the same corpus and positions before attributing outcomes to context. | Supply `--labels` from another corpus with overlapping `_pos` values and valid PRIMARY-arm fields. Those outcomes acquire the validated snapshot’s CRT states and context without rejection. | Med | 99 | Validate label-manifest corpus identity against the admitted corpus and snapshot; check positional timestamp alignment before emitting rows. |

**Need to see**

- Label and snapshot manifests from any particular run to determine whether that run encountered this mismatch: **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0203

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

`DriverConfig.from_dict` requires the four declared keys and performs the displayed conversions. Inspection of `DriverConfig` and `require_all` resolved the relevant dependencies.

**Need to see:** None.

**Pytest tests for High issues:** None.

## PACKET B-0204

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/queries.py:165 | Keeps opportunity values whenever a column also exists in clean labels. This reverses `join_ledger`’s clean-label precedence and can replace governing outcomes or clean-label features. | Preserve clean labels as the governing outcome surface, consistently across both join implementations. | Matching identities where opportunities contain `y_tp1=[0]` and clean labels contain `y_tp1=[1]`; `join_cols` returns `0`. An opportunity column containing only `None` also suppresses valid label values. | Med | 100 | Apply clean-label precedence to shared columns, or explicitly reject conflicting authoritative fields. |
| 2 | src/research/evidence/driver.py:102 | Declares `bar_x_direction_matches=True` from aggregate timestamp counts and equal input lengths, without checking directions or matching identities. | Verify one long and one short per complete identity, and agreement between the two populations. | Opportunities have two long rows at timestamp A; labels have two rows at unrelated timestamp B. The flag is true despite no matching timestamps and no opportunity short row. | Low | 100 | Validate identity uniqueness, direction pairs, and equality of identity sets. |
| 3 | src/research/evidence/queries.py:85 | Converts NaN and infinity to floats and retains them. `feature_effectiveness` excludes only `None` outcomes, so nonfinite outcomes enter means and coverage counts. | Treat nonfinite outcomes as unavailable before calculating contrasts. | Forty finite feature values paired with one `y_tp1="nan"` and 39 zeros produce a nonfinite group mean and contrast instead of excluding the invalid outcome. | Med | 100 | Return `None` for nonfinite conversions and exclude them from outcome counts. |
| 4 | src/research/evidence/queries.py:258 | Assigns contrast confidence using total usable rows, although a median split can leave one comparison group with very few observations. | Base contrast confidence on the support in both comparison groups. | A feature has 1,000 zeros and six values `1…6`; outcomes are zero for the zeros and one for the six positive values. The median split has groups of 1,000 and 6, yet the contrast receives `LIKELY` from total `n=1006` and delta `1`. | Med | 98 | Require adequate support in both groups before assigning contrast confidence; otherwise mark the contrast `INSUFFICIENT`. |

**Need to see**

- Actual overlapping columns and invalid-value frequencies in a particular input pair to establish historical impact: **UNVERIFIED**.
- `median`, `EvidenceRecord`, and the confidence helpers were resolved by reading their imports and implementation.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0205

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The frozen magnitude-prior object explicitly defines diagnostic success through sign agreement and the overlay through weights `1+k` and `1−k`. The reviewed functions implement those definitions; normalization or a required positive contrast would change the declared object.

**Need to see:** None. `_sign`, `_mean`, and the corpus fingerprint prefix were inspected.

**Pytest tests for High issues:** None.

## PACKET B-0206

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/magnitude_prior.py:67 | Accepts any non-`None` MFE, including NaN and infinity, despite declaring finite MFE units. Timing outcomes likewise lack a finiteness check. `_arm_cells` counts these values as observations. | Enforce finite MFE membership and exclude unavailable or nonfinite timing outcomes from Arm T. | A valid timestamp, side and trend sign with `y_mfe_r="nan"` is retained and counted in its agreement cell. Repeated invalid rows can satisfy the cell-count floor while producing a nonfinite contrast. | Med | 100 | Check `math.isfinite` before admitting MFE rows; normalize nonfinite timing values to missing and exclude them from timing statistics. |

**Need to see**

- Input data from a particular run to determine whether nonfinite values affected its metrics or verdicts: **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0207

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/mother_range_prior.py:84 | Passes a missing or unparseable trend reading, normalized to `None`, into `_agree`. That helper handles zero but compares `None` against `±1`, returning `False` for either valid side. Unknown priors therefore enter the disagree cell. | Exclude unknown priors from both cells, preserving the declared `trend_bias ∈ {+1,−1}` population and unknown handling. | A detected long entry joins a clean-label row with `features.trend_bias=None` and finite MFE. It is recorded as `agree=False` and counted as disagreement. | Med | 100 | Guard unknown trend readings before calling `_agree`, or make `_agree` return `None` for unknown input. |
| 2 | src/research/evidence/mother_range_prior.py:70 | Copies nonfinite MFE and timing values into joined entry rows. The shared `arm_cells` excludes only `None`, so NaN and infinity count toward cell support and contaminate means. | Admit finite MFE units and exclude nonfinite timing outcomes from the timing arm. | A detected entry with a valid trend sign joins a row containing `y_mfe_r="nan"` or `y_time_to_mfe="inf"`. The corresponding cell count increases despite an invalid measurement. | Med | 100 | Validate outcome finiteness before populating study rows; retain missing-value accounting for excluded timing outcomes. |

**Need to see**

- The clean-label lineage and clock metadata for a particular run to verify alignment with corpus-store bars, whose `records()` timestamps are canonical UTC. `_ts` formats timestamps but does not establish clock equivalence. Actual clock mismatch is **UNVERIFIED**.
- Actual missing-prior and nonfinite-outcome frequencies to determine historical impact: **UNVERIFIED**.
- The unresolved corpus `records()` and timestamp parser dependencies were inspected.

**Pytest tests for High issues:** None; no High issues reported.

STATUS: DONE
checked: 2026-10-26
