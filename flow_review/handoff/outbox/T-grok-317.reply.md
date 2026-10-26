reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET B-0268

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/execution_plan.py:209–215` (packet) | Falls back to the base TP1 multiplier when the intent-specific key is absent. Live explicitly rejects that case (`src/runtime/live_engine_hook.py:187–203,1196–1209`). | Preserve the live policy or explicitly declare the divergence. | An executing CONTINUATION plan with a base multiplier but no `tp1_atr_multiplier_continuation` receives levels offline; live produces a missing-config rejection. | Med | 99 | Share the live multiplier validation and expose its rejection. |
| 2 | `src/research/model_runners/adapters/execution_plan.py:287–296` (packet) | Always anchors SL to the current bar; never supplies `sl_override`. Live honors `execution_planner.live_sl_anchor` (`src/runtime/live_engine_hook.py:213–253,1210–1254`). | Honor the selected anchor or explicitly restrict this adapter to `current_bar`. | With `live_sl_anchor="crt_engine_stop"`, a shadow stop differs from the current-bar stop—or no shadow setup exists. The adapter still computes current-bar levels. | Med | 99 | Require the shadow stop context for that policy, or reject unsupported configurations. |
| 3 | `src/research/model_runners/adapters/execution_plan.py:297–306` (packet) | Emits unrounded SL/TP and computes RR from them. Live rounds levels to symbol precision before calculating RR (`src/runtime/live_engine_hook.py:1256–1270`). | Mirror the live price-rounding order. | XAUUSD has precision 2; a computed stop of `99.993` stays unrounded offline but becomes `99.99` live, changing risk geometry. | Med | 99 | Resolve symbol precision, round levels, then calculate RR from the rounded prices. |
| 4 | `src/research/model_runners/adapters/execution_plan.py:315–318` (packet); current source `:322–323` | Calculates `position_size_hint` by directly dividing money by price distance. Current source uses `max_sl_inr / risk_dist`; live converts INR to USD, divides by contract size, and applies broker lot constraints (`src/runtime/live_engine_hook.py:1291–1311`; `src/core/position_sizing.py:145–150`). | Emit the same lot-denominated hint as live. This is a currency/contract-unit defect, separate from KNOWN F-111’s percent/fraction issue. | INR risk budget `8400`, USD/INR `84`, XAUUSD contract size `100`, risk distance `1`: current adapter returns `8400`; the live sizing bridge returns `1` lot with compatible lot limits. | Med | 99 | Use `instrument_spec` and `size_trade_lots`, preserving the live unavailable-hint behavior. |

Classification: **CONFIRMED DEFECT** — undeclared differences violate the adapter’s stated live-composition parity.

Snapshot note: the packet’s balance-based sizing expression is stale; current source uses the selected account’s INR stop budget. Finding 4 concerns the unit conversion still missing in current source.

Need to see: none for these source-level mismatches. The active configuration selects `current_bar`, so finding 2 is conditional on the alternate supported policy.

High-issue pytest tests: none; no High issues assigned. Runtime reproduction and test outcomes: **UNVERIFIED**.

## PACKET B-0269

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/feature_cluster_similarity.py:142–155` | Removes the top-level vector when `emit_vectors=False`, but retains `meta["vector"]` through the nested-dict list branch. The production scorer returns the original gate result as `meta`, including its vector (`src/engines/zone_cluster_score.py`, `src/engines/feature_cluster_similarity.py:323–327`). | Make vector emission genuinely opt-in throughout the returned payload, retaining width metadata. | `native={"vector":[1.0,2.0],"meta":{"vector":[1.0,2.0]}}`, `emit_vectors=False`: the vector remains under `meta`. | Med | 100 | Apply the vector-emission policy to nested metadata as well as the top-level field. |

Classification: **CONFIRMED DEFECT** — the nested output defeats the documented vector opt-out.

Need to see: none for this source-level finding.

High-issue pytest tests: none; no High issues assigned. Runtime reproduction and test outcomes: **UNVERIFIED**.

## PACKET B-0270

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/fusion_compute.py:162` | Labels a static four-component configuration snapshot `weights_used`. `FusionEngine.compute` can remove the zone weight when its health tracker declares it dead and includes the configured strategy-consensus weight in its denominator (`src/core/fusion_engine.py:521–535`). | Report the effective aggregation weights, including exclusions and any consensus contribution. | Two consecutive zero zone scores make the zone tracker dead; fusion excludes its weight, while `weights_used` continues reporting its configured positive weight. | Med | 99 | Have fusion expose its effective weights; propagate those. Label static values separately as configured weights. |

Classification: **CONFIRMED DEFECT** — the reported weights can misdescribe the calculation that produced the score.

Need to see: none. The unresolved calls were resolved by reading the adapter constructor and `FusionEngine.compute`.

High-issue pytest tests: none; no High issues assigned. Runtime reproduction and test outcomes: **UNVERIFIED**.

## PACKET B-0271

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The accessor returns the wrapped engine, and scoring delegates to `EmaMomentumKernel.compute`. Its canonical-width check and three explicitly required inputs match the production computation’s checks.

Need to see: none for the reviewed delegation. Runtime behavior and test outcomes: **UNVERIFIED**.

High-issue pytest tests: none.

## PACKET B-0272

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/gaussian_ml.py:35–48` | Validates an artifact beneath the supplied `repo_root`, then strips its absolute root before loading. `load_gaussian_model` opens `Path("models") / name` relative to the process working directory (`src/training/trainer.py:45,471`). The reported hash still comes from the originally selected artifact. | Load the exact artifact that was validated and hashed, independently of working directory. | `repo_root=D:/Tradelatest`, artifact beneath that root, but CWD is another checkout. Loading either fails or reads that checkout’s same-named model while reporting the original artifact’s hash. | Med | 99 | Pass the resolved absolute artifact path to the loader, or give the loader an explicit model root. |

Classification: **CONFIRMED DEFECT** — path resolution can detach the loaded model from its reported provenance.

No additional findings in the supplied schema resolution, EnvelopeNet initialization, bar-context iteration, or format parsing.

Need to see: none for the path mismatch. Actual loading from another working directory and model availability there: **UNVERIFIED**.

High-issue pytest tests: none; no High issues assigned.

## PACKET B-0273

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Source inspection confirms name-ordered extraction, width validation, scaling, and delegation to the trained model. The production predictor calculates expected RR using weights `[0.0, 0.5, 1.5, 2.5]`; an extreme negative expected RR is therefore not a supported finite-output counterexample to the sigmoid.

Need to see: none for the reviewed path. Artifact-specific numerical behavior and test outcomes: **UNVERIFIED**.

High-issue pytest tests: none.

---
SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of B_batch30  
Decision/Output: Reviewed all six packets; reported source-grounded findings and excluded KNOWN items.  
Belief Update / ROI / Goal: Static comparison identified adapter parity and provenance gaps; runtime effects remain unverified.  
Open Questions: Runtime reproduction and regression outcomes.  
Next Step: Separately authorized validation and remediation.  
Files changed: none. Tests or scripts run: none.  
---

STATUS: DONE

checked: 2026-10-26
