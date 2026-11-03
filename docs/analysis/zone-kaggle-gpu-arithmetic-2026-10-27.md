# Zone model arithmetic on Kaggle GPU

Date: 2026-10-27. Status: measured research experiment; no live-path change.

## Result

**GPU computation works through the existing local Kaggle MCP service.** The private notebook completed on a Tesla T4 using float64. Batch arithmetic was faster than the NumPy baseline on the same Kaggle host; one observation was slower on GPU. This supports GPU experiments for batch research, not a remote GPU call for every live candle.

- [Canonical private notebook](https://www.kaggle.com/code/chaithanyakumara/synthetic-gaussian-gpu-arithmetic-2026-10-27).
- [Downloaded GPU measurements](zone-kaggle-gpu-results-2026-10-27.json).
- [Returned synthetic reference cases](zone-kaggle-gpu-reference-2026-10-27.json).
- [Local verification against repository CPU functions](zone-kaggle-gpu-local-verification-2026-10-27.json).

Notebook ID: `141059084`; version number: `1`; machine shape: `NvidiaTeslaT4`; private visibility and GPU enablement confirmed by `get_notebook_info`; session status `COMPLETE`.

The remote notebook contains only generic Gaussian arithmetic and seeded synthetic parameters/observations. **No repository source, trained model parameters, actual feature names, credentials or market corpus were uploaded.** Actual repository functions were used locally to check returned numerical cases.

## The equation already used by the zone model

The CPU authority is `compute_gaussian_score` in `src/bitnet/zone_cosine_searcher.py`. For feature vector x and zone j:

\[
z_{ji}=\frac{x_i-\mu_{ji}}{\max(\sigma_{ji},10^{-9})},\qquad
S_j=\operatorname{clip}_{[0,1]}\left(
\frac{\sum_i w_{ji}\exp(-z_{ji}^2/2)}{\sum_i w_{ji}}
\right).
\]

Each feature contributes a Gaussian similarity; the result is a weighted average of these contributions. It is not a joint multivariate Gaussian density or a calibrated win probability. The CPU function returns zero for a zero total weight; the GPU experiment covers finite inputs with positive sigma and positive total zone weight. It includes individual zero feature weights but does not certify every legacy/malformed-input branch.

`BitNetZoneGate` chooses the largest zone similarities. With the selected cluster settings, let t be the top three scores, sorted descending. The authority is `compute_weighted_cluster_score` in `src/engines/feature_cluster_similarity.py`:

\[
C=\begin{cases}
0,&\max(t)-\min(t)>0.15\ \text{or}\ \sum t<10^{-12},\\
\sum_i\left(\frac{t_i}{\sum t}\right)t_i,&\text{otherwise}.
\end{cases}
\]

The ordinary cluster check passes when `C >= 0.25`. The formula can be written as `sum(t²)/sum(t)` algebraically, but reduction order can affect floating-point rounding. The experiment checks absolute error and threshold outcomes separately.

Local source inspection confirmed the selected artifact has 8 zones, 38 ordered inputs and 24 nonzero feature weights per zone. Its session weights are zero in all eight zones. Session encoding is still required to construct the trained input vector; named rule values remain distinct. The remote synthetic model uses the same dimensions but different, arbitrarily generated parameters, and is not the selected trained artifact.

## Worked numerical solution

Use the previously discussed synthetic observation `[100, 0.8, 1]` and three zones:

| Zone | Mean | Sigma | Weights | Similarity |
|---|---|---|---|---:|
| A | `[100, 0.8, 1]` | `[2, 0.1, 1]` | `[1, 1, 1]` | 1.0 |
| B | `[100, 0.75, 1]` | `[2, 0.1, 1]` | `[1, 1, 1]` | 0.9608323008615317 |
| C | `[100, 0.85, 1]` | `[2, 0.1, 1]` | `[1, 1, 1]` | 0.9608323008615319 |

For zone B, the middle feature is 0.5 sigma from its mean. Its contribution is `exp(-0.125) = 0.8824969026`; the other two contributions are 1. Hence its score is `(1 + 0.8824969026 + 1) / 3`.

The top-score spread is approximately `0.0391677`, below `0.15`. The weighted cluster result is **0.9742382541374037**, above `0.25`, so this synthetic zone check passes. CPU and Kaggle GPU returned exactly the same values for this example. This is a similarity result; the remaining decision and risk checks still own trade approval.

## What can be solved analytically

For a single feature and a single Gaussian, `S >= theta` gives:

\[
|x-\mu|\leq\sigma\sqrt{-2\ln\theta},\quad 0<\theta\leq1.
\]

At `theta=0.25`, the boundary is approximately **1.6651092223 sigma** from the mean.

For one varying feature within a weighted zone, hold the others fixed. Let A be their weighted contribution and W the total weight. For positive weight w on the varying feature:

\[
q=\frac{\theta W-A}{w}.
\]

If `q <= 0`, that feature cannot alone cause rejection while the others remain fixed. If `0 < q <= 1`, its allowed distance is `sigma * sqrt(-2 * ln(q))`. If `q > 1`, no value of that feature can meet the threshold. A zero-weight feature has no effect on the score.

The complete top-three cluster gate also switches selected zones and applies a spread rejection. It therefore has no single universal feature-distance boundary. GPU batch evaluation can explore those regions. It does not uniquely solve training means, sigmas, weights or a profitable threshold without a training objective and labeled evidence.

## Measured timings

Five warmed repetitions per row; medians shown. GPU transfer timings include host-to-device observations and device-to-host scores/cluster results. Model tensors are already resident. Timings are on the Kaggle host; laptop-to-Kaggle communication, notebook startup, compilation, model loading and full pipeline execution are excluded.

| Synthetic observations | NumPy CPU | GPU including transfers | Speedup over NumPy |
|---:|---:|---:|---:|
| 1 | 0.062 ms | 0.591 ms | 0.11x (GPU slower) |
| 1,024 | 6.577 ms | 0.803 ms | 8.19x |
| 16,384 | 70.204 ms | 8.378 ms | 8.38x |
| 131,072 | 444.199 ms | 38.236 ms | 11.62x |

These are initial microbenchmarks, not an operational service guarantee. Timing order and device/session state can affect the measurements: for example, the largest resident-only median was higher than the separately timed transfer-inclusive median. The raw report retains all timing ranges. The speedup comparison uses the measured NumPy baseline, not the much slower generic Python scalar loop.

Recommendation from this experiment: use Kaggle GPU for batched arithmetic research and prospective parameter-grid evaluation. Keep single-candle scoring local under the current architecture. No production GPU backend or model activation is introduced here.

## Numerical verification

- Remote float64 GPU versus NumPy: 148,481 synthetic observations, each scored against eight zones; maximum score and cluster absolute error no greater than `5.551115123125783e-16`. Zero sampled threshold disagreements.
- Remote scalar arithmetic spot checks: up to 512 observations per batch, with an absolute tolerance of `1e-12` declared before computation.
- Independent local check: the real repository CPU functions evaluated the downloaded 32 observations against eight synthetic zones (256 zone comparisons). Maximum score error `3.3306690738754696e-16`; cluster error `2.220446049250313e-16`; zero decision disagreements.
- Three near-threshold probes around the one-feature `0.25` boundary produced no disagreements in this run. This does not prove all floating-point boundary cases. A future live backend needs a declared policy for CPU adjudication near threshold, spread and tiny-total boundaries, plus full scorer/EngineRunner integration coverage.
- Only the configured three-neighbor cluster branch was exercised. Legacy artifacts, singleton fallback, invalid values, hot reload, neutral fallbacks, overrides, full model resolver construction and economic outcomes were not GPU-certified.

The local source hashes and downloaded-file hashes are preserved in the verification JSON. The selected model was inspected locally only; its parameters were not used in the remote synthetic benchmark. The named-rule/model-vector boundary and FR-145 handoff correction are unchanged.

## GPU environment and export boundary

The local machine reports Intel HD Graphics 620. Its OpenCL driver advertises `cl_khr_fp64`, but local GPU execution was not attempted after the user directed this experiment to Kaggle. Installed local PyTorch is CPU-only and reports no CUDA devices. Kaggle supplied the actual Tesla T4 CUDA execution. Khronos defines the double-precision OpenCL extension in the [official specification](https://registry.khronos.org/OpenCL/specs/unified/refpages/man/html/cl_khr_fp64.html).

Automatic approval review rejected an initial proposed notebook containing repository scorer source and the selected trained artifact because export of those private materials was not clearly authorized. That submission did not proceed. The successful private notebook was rebuilt to contain only generic arithmetic and synthetic data. Validation against actual source remained local.

Repository-wide governance completion is separate from numerical experiment success; existing shared-tree changes and documentation citation failures remain disclosed in the completion manifest.
