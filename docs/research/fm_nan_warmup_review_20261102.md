# Warmup, unavailable measurements and fallback removal

Date: 2026-11-03. User-authorized targeted fixes following the earlier documentation hold. The broader semantic/model program remains unapproved.

## What NaN meant here

Warmup bars supply historical observations to rolling equations. They are retained until every producer has calculated its features, then the derived leading prefix is excluded from decision/model inputs. On the inspected active windows the longest chain is `20 + (10-1) + (50-1) = 78` bars. The resolver now also accounts for longer ATR, RSI, source-volume and adaptive-volume readiness windows rather than assuming the trend chain always dominates.

NaN is **not exclusively warmup**. A zero-range candle has no body/range or wick/range fraction, and missing event/level/source references can occur later. Removing those markers by filling zero/one would fabricate measurements. Internal unavailable markers remain; finite-only boundaries prevent them becoming admitted canonical vectors or resolver inputs. Optional noncanonical context/reference fields may remain unavailable or be omitted.

## Measured disturbances and new behavior

- Healthy deterministic synthetic frame: **400 source bars → 78 warmup bars excluded → 322 rows × 79 finite values**, zero nonfinite output values.
- Same computed frame with an unavailable body ratio at source bar 100: the prior finalizer silently returned 321 rows and deleted that timestamp. The new finalizer refuses the frame, names bar 100 and `body_ratio`, and retains its 400-row history.
- Physically valid flat OHLC at source bar 150: body/upper-wick/lower-wick ratios are unavailable after warmup. The new boundary refuses them explicitly. This is a non-warmup domain problem, not extra historical data to discard.

These are controlled software/domain probes, not a measurement of trading returns or native terminal-feed quality. [Machine-readable measured effects](/C:/Users/Hi/Documents/Codex/2026-11-02/pi/outputs/fm_nan_measured_effects.json) is also delivered in the workspace outputs directory.

## Removed substitutions in the reviewed paths

| Scope | Previous substitution | Current behavior |
|---|---|---|
| Timeline | dropna across all canonical rows | exclude only derived warmup; refuse later nonfinite values with source position/feature diagnostics |
| Resolver | NaN propagation, NaN/nonnumeric-to-zero supply | finite-only supply; zero/propagate policies refused; construction identity versioned |
| FM-062 | undefined source-volume ratio replaced with 1 | full-window positive source mean required; no price-proxy substitution |
| Range proxy | undefined range/rolling-range ratio replaced with 1 | unavailable until a positive complete reference mean exists; remains a distinct non-volume quantity |
| FM-063 | fixed-threshold seed and fixed-threshold warmup fallback | one adaptive rule over valid ratios; calibration readiness contributes to derived warmup |
| FM-024 | invalid volatility ratio replaced with neutral 1 | unavailable; scalar and batch guard finite/positive inputs |
| FM-021 / FM-095 | invalid active retest dependencies replaced with 0 | unavailable active measurement; preserve known no-retest flag=0 encoding separately |
| FM-027 / FM-028 / FM-029 | undefined denominator/body replaced with numeric 0 | unavailable result; no invented displacement/retrace/rescaling |
| FM-025 / FM-026 | missing level/distance replaced with distance 10 and invented pressure | preserve absence in batch/live producers; inject declared decay explicitly, no scalar decay default |
| Structural internals | missing swing reference prices replaced with 0 | preserve missing references; internals are not canonical model fields |
| FM-065 / FM-093 | pre-founding event age replaced with zero | unavailable until a founding sweep exists; zero only on an actual event bar |
| Event dependency | missing sweep series replaced with retest grouping | missing sweep dependency raises; no substitution of a different event |
| Strategy reads | float casts admit NaN and infinity | nonfinite numeric inputs refused while valid zero remains valid |
| Context | missing/nonfinite side represented as no-zone zero | missing field omitted; valid side=0 remains known no zone |
| Pattern helpers | NaN/nonbinary flags treated as no-pattern or any-positive pattern | finite binary flags required; product/max-weight equations now agree on admitted domain |
| Zone proximity | missing eligible bounds skipped into a valid zero proximity | unavailable result; no false distance/proximity observation |
| Scorer inputs/weights | nonfinite/negative event age clamped into a confident time score; implicit weight tuple | explicit finite measurements and supplied weights required; nonfinite model scores refused |
| Gaussian import | missing canonical implementation replaced by guessed Gaussian parameters/weights/indices | missing dependency is an explicit ImportError; no substitute score |

Known no-event zeros and declared formula/configuration parameters remain distinct from missing-data fallbacks. For example, a known retest flag of zero retains the no-retest encoding, while invalid dependencies for an active retest are unavailable. This is not a claim that every optional fallback/default throughout the repository has been audited. Historical copies and obsolete configuration metadata are preserved; current reviewed producers no longer read the removed volume/liquidity/Gaussian fallback knobs.

## FM meaning revisions

| FM | Version |
|---|---|
| FM-021 | 1 → 2 |
| FM-024 | 1 → 2 |
| FM-026 | 1 → 2 |
| FM-027 | 3 → 4 |
| FM-028 | 2 → 3 |
| FM-029 | 1 → 2 |
| FM-062 | 2 → 3 |
| FM-063 | 2 → 3 |
| FM-065 | 2 → 3 |
| FM-093 | 2 → 3 |
| FM-095 | 2 → 3 |

No FM IDs or canonical vector slots were added. The eleven revised identities are `registered`, with prior version/formula/lifecycle preserved in `prior_contract_revision`; earlier certification is not inherited. All current global semantic-equality fields remain UNVERIFIED. FM-025's source-absence handling and FM-041's invalid-close/ATR guard were aligned to existing unavailable-input contracts without creating identities.

The range-proxy ratio and revised volatility-ratio expression have exact source-bound adjudications, preserving the old fallback-one records. Two existing scalar classifications were re-reviewed for their changed input domain; the FM-020 scalar was corrected from a candle-body-ratio family to the displacement/ATR family. Unknown consumer/model reachability remains explicit.

## Validation and limits

The final required/acknowledged scoped checks are executed by the construction validator, with results and source hashes in `docs/governance/build_manifests/fm_nan_readiness_20261102.completion.json` and workspace output `fm_nan_validation.json`. Do not substitute earlier partial test runs for that final state-bound result.

Historical diagnostics in `fm_nan_domains.xml` recorded 225 passes and 148 failures at that diagnostic snapshot. Some assert removed zero/one sentinels; others assert a retired scorer formula or previously superseded flat-bar behavior. Those failures are retained and reported, not hidden by restoring fabricated measurements. Historical-output parity is not the user's acceptance criterion. This does not waive current required checks or grant repository approval.

Strict refusal is a material behavior change: zero-volume data cannot supply a participation ratio; event age is unavailable before a founding event; a later undefined canonical feature stops that batch with a reason. If continuous operation should skip only affected decisions, that requires an explicit per-bar/per-consumer readiness policy and model-compatible masks; silently dropping an interior row or inserting a neutral value is not an equivalent solution.

Native MT5 clock/volume provenance, existing trained-model compatibility and the prior broader approval queue remain open. No deployment, model promotion, account restriction, production config or artifact retraining was performed. Broader equation/consumer review continues separately.
