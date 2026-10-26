reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were created, edited, or deleted. No tests or scripts were run. Runtime reproduction and test outcomes are **UNVERIFIED**; findings below follow from source inspection.

## PACKET B-0322

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/probes/scoreboard.py:24–47`; `:8–11` | Counts NaN observations toward sample size and win-rate denominator, while excluding them from both PF sums. Consequently, PF can look excellent alongside an invalid expectancy. | Reject nonfinite observations or explicitly report invalid measurements consistently across all metrics. | `scoreboard_row("x", [1.0, float("nan")], n_universe=2, n_eligible=2)` produces `n=2`, `PF=9999.0`, `win_rate=0.5`, and NaN expectancy. | Med | 99 | Validate that every observation is finite before computing metrics; fail explicitly on invalid values. |

Need to see:

- An explicit finite-input guarantee, if validation is intentionally delegated to callers. The inspected wrapper does not enforce one. Whether actual recorded inputs contain nonfinite values is **UNVERIFIED**.

High-issue pytest tests: None; no High issues identified.

## PACKET B-0323

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The inspected caller supplies canonical state labels. Transition counting, row normalization, and normalized entropy agree with the documented behavior for those inputs.

Need to see: None.

High-issue pytest tests: None; no High issues identified.

## PACKET B-0324

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/process_characterization.py:135–137` | Divides overlapping, globally demeaned q-return squared deviations by `m-1`, then by `q`. This omits the finite-sample normalization of the named Lo–MacKinlay estimator. | Normalize the overlapping sum by `q * (T-q+1) * (1-q/T)` before dividing by the one-period variance. | `returns=[1,2,3,4], q=2`: the implementation gives `1.2`; the Lo–MacKinlay normalization gives `1.6`. These values are derived algebraically, not executed. | Med | 98 | Replace the q-period variance denominator with the named estimator’s normalization, retaining the insufficient-data and zero-variance guards. |
| 2 | `src/research/process_characterization.py:271–282` | Derives `direction_near_coinflip` from entropy over six joint volatility/direction destinations, normalized by `log(6)`. Volatility predictability therefore changes a flag purporting to describe direction randomness. | Measure direction entropy separately from destination volatility when making a direction-only claim. | Fair, independent up/down directions with a constant volatility band have row entropy `log(2)/log(6) ≈ 0.387`; the direction flag is false despite coin-flip direction. | Med | 99 | Collapse destination probabilities into up/down probabilities and normalize by `log(2)`, or rename the flag to describe joint-state unpredictability. |

Need to see: None for these findings. The ATR helper was inspected and uses the documented trailing true-range mean.

High-issue pytest tests: None; no High issues identified.

## PACKET B-0325

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The inspected `_conditional_entropy_bits` helper correctly weights each current-direction row by its frequency. Cross-band pairs are excluded as explicitly specified, and the global result weights the remaining per-band entropies by pair count.

Need to see: None.

High-issue pytest tests: None; no High issues identified.

## PACKET B-0326

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/process_diagnostics.py:76–78`, `:307–309` | Represents an unavailable Ljung–Box result as NaN Q with `reject_at_5pct=False`, then interprets that false value as affirmative evidence for `returns_linearly_uncorrelated`. | Require a valid test statistic before setting an affirmative thesis flag. | `run_diagnostics([])` reaches an unavailable lag-20 result but sets `returns_linearly_uncorrelated=True`. The same occurs with fewer than 21 returns under default lags. | Med | 100 | Check that Q is finite and the test is available; expose insufficient evidence explicitly. |
| 2 | `src/research/process_diagnostics.py:295–315` | Computes significance for `atr_t__sign_next`, but excludes that result from `nonlinear_direction_info`. | Include all relevant measured direction-information channels in the summary, or explicitly narrow the flag’s stated scope. | ATR-bin MI is significant while sign MI and coarse volatility-band MI are not. The raw result reports direction information, but the summary flag remains false. Such a result combination is discarded directly by the shown Boolean expression; a concrete candle-series reproduction is **UNVERIFIED**. | Med | 98 | Include `atr_t__sign_next.significant` in the Boolean expression, or report separate channel-specific flags. |

Need to see:

- A narrower authoritative definition of `nonlinear_direction_info`, if excluding the ATR channel is intentional. The module describes all three MI pairs as diagnostics.
- Runtime reproduction of both examples is **UNVERIFIED**.

High-issue pytest tests: None; no High issues identified.

## PACKET B-0327

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/corpus_store.py:400`, `:438` | Includes the candle exactly at `end` in the detection window. Both the reader docstring at `:338` and `ResearchConfig` at `src/research/config.py:82` describe `[start, end)` semantics. | Under the documented contract, treat `end` as exclusive, including when tail candles are returned. | Consecutive windows ending and starting at `00:15` both mark the `00:15` candle in-window. `HypothesisRunner.run_instrument` then permits detection on that boundary candle in both windows, subject to warmup. | Med | 95 | Use `t >= end` to locate the upper boundary and `ts < end` for membership, if the documented half-open contract is authoritative. |

Need to see:

- **Contract conflict:** `tests/test_corpus_store.py:137–138` contains assertions consistent with inclusive-end behavior, whereas the reader and research-config documentation specify an exclusive end. The intended authoritative boundary requires resolution before changing behavior. Test execution is **UNVERIFIED**.
- No listed KNOWN items are re-reported.

High-issue pytest tests: None; no High issues identified.

---

SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: T-grok-323, batch36 semantic review  
Decision/Output: Reviewed all six packets through file reading and search; returned findings in-message.  
Belief Update / ROI / Goal: Source inspection supports the reported inconsistencies; runtime outcomes remain UNVERIFIED.  
Open Questions: Finite-input guarantees, nonlinear-information flag scope, and endpoint contract conflict.  
Next Step: Resolve the identified contracts before an independently authorized implementation or execution turn.

STATUS: DONE

checked: 2026-10-26
