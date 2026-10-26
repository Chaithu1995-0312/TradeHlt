reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files changed and no tests or scripts ran. Findings are supported by source inspection; runtime reproduction and test outcomes are **UNVERIFIED**.

## PACKET B-0274

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None. Read `CandleCommitment.compute` and `require_feature_keys`; the adapter supplies the required price fields and returns the production engine’s dictionary.

**High-issue pytest tests:** None required.

## PACKET B-0275

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/rr_trained.py:94` | Computes `ml_score_raw` and `score` using a hardcoded divisor of `3.0`. Production arithmetic uses `_ML_RR_SCALE`, loaded from `rr_model.ml_rr_scale` (`src/config_layer/rr/rr_trained.py:71,532`). | Observe the production model’s configured raw ML transformation while bypassing the confidence gate. | With `ml_rr_scale=1.0` and clamped expected RR `3.0`, production computes sigmoid(3), approximately `0.9526`; the adapter computes sigmoid(1), approximately `0.7311`. | Med | 98 | Expose shared production raw inference arithmetic and use the same resolved scale; retain the deliberate gate bypass. |

The active configuration currently declares `ml_rr_scale: 3.0` (`configs/production/v2_htfcrt_2026_08.json:810`), so this divergence is conditional on a different configured scale.

**Need to see:** None for this finding. Whether raw confidence intentionally uses a different clipping ceiling from production remains **UNVERIFIED**; it is not reported as a defect.

**High-issue pytest tests:** None required.

## PACKET B-0276

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None. Read `TradeNetV2.predict` and its v2 output construction. The production model returns `tradenet_score`; the adapter preserves that output and adds the primary `score` alias. It raises when prediction returns `None`.

**High-issue pytest tests:** None required.

## PACKET B-0280

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/runner.py:157-166` | Uses a run ID with second precision, then permits an existing output directory. Writers subsequently overwrite existing artifact files. `make_run_id` at `envelope.py:131-132` supplies no additional uniqueness. | Give distinct runs distinct artifact directories, including concurrent runs. | Two runs for the same model, instrument and output root reach `make_run_id()` within one UTC second. Both target the same directory; artifacts can be overwritten or mixed. | Med | 100 | Add a unique suffix and reserve the directory exclusively; retry on collision. |
| 2 | `src/research/model_runners/runner.py:90,111-118,179-180` | Loads the corpus without passing or checking `req.instrument`, but passes that requested instrument to adapters and records it in the manifest. The corpus loader independently infers its instrument from the filename. | Keep corpus identity, feature-calendar identity, adapter instrument and reported instrument consistent; reject a mismatch. | An admitted `XAUUSD_M15.csv` with `req.instrument="EURUSD"` builds features for the corpus instrument but labels the run EURUSD and passes EURUSD to instrument-aware adapters. | Med | 98 | Pass the requested instrument through corpus admission and compare the admitted identity before enrichment and scoring. |

For finding 2, source evidence is `substrate.py:86`, `corpus_store.py:725-730` and `corpus_store.py:625`: loading infers the symbol when no instrument is supplied, and the resulting frame carries its instrument.

**Need to see:**

- The intended meaning of `LATEST.json`. It is updated before the error-rate gate (`runner.py:217-242`), so a rejected attempt becomes latest. Whether that violates a successful-run contract is **UNVERIFIED**; no consumer establishing that contract was found in the inspected model-runner package.

**High-issue pytest tests:** None required.

## PACKET B-0281

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None for the supplied builders and validation path. The live exclusion set includes later feature additions beyond those shown in the packet. No new defect is established by the older schema-width wording, and KNOWN F-076 is not re-reported.

**High-issue pytest tests:** None required.

## PACKET B-0282

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/envelope.py:94-114` | Checks failures of the SHA and status queries, but does not check failure of the branch query. It returns `available: true` with `branch: None` and no recorded error. | Record a failed provenance lookup, as the function’s documented contract requires. | `git rev-parse HEAD` and `git status --porcelain` succeed, while `git rev-parse --abbrev-ref HEAD` exits nonzero. | Low | 100 | Check `branch is None`; record the branch-query failure while retaining any successfully collected provenance. |

No additional findings in `array_stats` or the supplied serialization functions.

**Need to see:** None for the finding. The subprocess failure scenario and serialization behavior were not executed; runtime reproduction is **UNVERIFIED**.

**High-issue pytest tests:** None required.

STATUS: DONE

checked: 2026-10-26
