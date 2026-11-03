# Two-year XAUUSD history: private Kaggle GPU scoring

Date: 2026-10-27. Status: extraction, GPU execution and numerical verification completed. No production change or economic certification.

## Outcome

The existing XAUUSD history was extracted locally, uploaded privately with the explicitly approved numerical zone parameters, and scored on a Kaggle Tesla T4 in float64. All 47,197 finalized observations were verified against the actual local CPU scoring functions.

| Measurement | Result |
|---|---:|
| Source M15 bars | 47,275 |
| Warmup/finalization rows removed | 78 |
| Scored observations | 47,197 |
| Trained inputs per observation | 38 |
| Model zones | 8 |
| CPU/GPU zone-score comparisons | 377,576 |
| Maximum score absolute difference, actual local CPU vs GPU | 5.551115123125783e-16 |
| Maximum cluster absolute difference, actual local CPU vs GPU | 5.551115123125783e-16 |
| Threshold disagreements | 0 |
| Timestamp/source-row alignment | Exact |
| Raw zone checks passed at 0.25 | 47,197 (100%) |
| Raw zone checks rejected | 0 |

**The computation works, but the configured zone threshold rejected no observations in this historical batch.** This is a result about the standalone historical zone calculation. It is not a trade acceptance rate, win rate or profitability result. Other setup, fusion, decision, execution and risk checks were not replayed.

## Source and extraction

- Physical source: `D:/Tradelatest/data/mt5/XAUUSD_M15.csv`.
- Source-clock range: `2024-05-22 01:00:00` through `2026-05-21 23:45:00`.
- Canonical UTC range before warmup: `2024-05-21 22:00:00` through `2026-05-21 20:45:00`.
- Finalized feature UTC range: `2024-05-22 17:30:00` through `2026-05-21 20:45:00`.
- Corpus identity: `XAUUSD_MT5_PHASE1_20260521`.
- Source SHA-256: `4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56`.
- Canonical admission: **WARN**, within configured thresholds; the gate reported **504 intra-session gaps**. No gaps were filled for this experiment.
- Basic physical-file scan: zero duplicate timestamps, invalid timestamps, missing cells or inconsistent OHLC relationships; timestamps sorted.

The corpus was admitted through `data_ingestion.corpus_store.load` with sequence and plausibility checks enabled. Its declared `mt5_icmarkets_xau` broker clock was converted through the existing clock authority. FeaturePipeline received the instrument-tagged canonical UTC frame and used the existing market calendar. Broker timestamps were not treated as UTC.

The projection follows the **existing historical mapping path** in `src/research/zone_mapping/build_corpus_zone_map.py`: canonical float32 feature values are promoted to Python floats, OHLCV values are replaced with enriched-frame precision, and `_extract_vector` assembles the selected model's trained feature order. Exported arrays and GPU arithmetic use float64. This preserves the current historical interface, including its float32 feature quantization; it does not claim a stateful live FeatureStore replay.

The selected configuration was `v2_htfcrt_2026_08`; the numerical model came from `models/zone_registry_v4_2026_07.json`, original SHA-256 `144a0c3feac7b30eb58522c66f09d9892dfc7a4ffb2561d3a338785b44e28d0b`. Source/config/model hashes were recorded and checked. No formulas, feature definitions, session encoders, thresholds, model selection or production files changed for this extraction.

## GPU computation and verification

The GPU computes the existing weighted per-feature Gaussian similarities, selects the largest three zone scores, applies the 0.15 spread condition and evaluates the existing weighted cluster score against 0.25. This experiment covers the normal configured multi-neighbor arithmetic with valid finite inputs. It does not exercise neutral fallback, override, disabled/underpowered paths or the complete EngineRunner/DecisionEngine handoff.

The full local reference uses `compute_gaussian_score` and `compute_weighted_cluster_score` from the repository. Returned arrays were compared using absolute tolerance **1e-12**, with zero permitted threshold disagreements. The complete score matrix, cluster scores, flags, timestamps and source-row identities were checked. The actual source hashes still matched after verification.

The GPU also ran an independent vectorized NumPy comparison on the Kaggle host: maximum score and cluster errors were `6.661338147750939e-16`, with zero threshold disagreements. Source code and credentials stayed local; the remote notebook contains the arithmetic implementation and reads the user-approved private data/parameter payload.

## Scores and business interpretation

| Cluster percentile | Score |
|---|---:|
| Minimum | 0.4292995344 |
| 25th | 0.6931216109 |
| Median | 0.7564725271 |
| 75th | 0.8135636042 |
| 95th | 0.8662129429 |
| Maximum | 0.9390755241 |

Every score exceeded 0.25. The minimum was approximately 0.1793 above the threshold, so floating-point rounding near that threshold does not explain the all-pass result.

Before changing the model or threshold, the next research question is why its weighted features and parameter scales produce no rejections in this history, and whether it distinguishes useful from poor setups on independently held-out observations. The present run does not establish train/test separation or certify the earlier unresolved feature-semantic bindings. Raising a threshold to produce a desired rejection count would not by itself establish economic value.

## Timings

Five warmed repetitions on the same Kaggle host, median times for all 47,197 observations:

| Arithmetic backend | Median |
|---|---:|
| Vectorized NumPy CPU | 192.83 ms |
| Tesla T4 float64, including host/device input/output transfers | 26.25 ms |
| Measured speedup over NumPy | 7.35x |

Dataset upload, Kaggle startup, local feature extraction, model loading and remote-download time are excluded. This is a batch-arithmetic measurement, not end-to-end live latency. GPU batching improved this workload; no per-candle remote GPU dependency is introduced.

## Blockers encountered and resolved

1. **Export approval:** the user explicitly approved the existing model means, sigmas and weights for private GPU scoring, in addition to requesting history transfer. No further model-export approval is pending for this run.
2. **Dataset attachment:** hosted MCP `save_notebook` accepted input-source fields but failed to mount the dataset. Notebook versions 1 and 2 stopped on missing input, matching the [reported Kaggle MCP attachment issue](https://github.com/Kaggle/kaggle-cli/issues/1140). The official Kaggle SDK submitted version 3 with the dataset correctly declared; MCP continued to provide status and output retrieval. Dataset creation also used the official isolated client because the MCP catalog lacked that operation.
3. **Timestamp representation:** the first private export mislabeled microsecond integers as nanoseconds. This was caught before any historical GPU scoring. Dataset version 2 explicitly encodes nanoseconds and verifies endpoints; the successful notebook pins its input to SHA-256 `db9c677a55cd4a80d38278321c8822459b07b12eb6f89a8d724c41af414c5820`. All returned timestamps match locally. Dataset version 1 is not the validated input.
4. **Earlier approval-service availability:** the interrupted preparation resumed after the user's continue request. It did not prevent the completed run.

There is **no remaining data-access or GPU-execution blocker for this completed experiment**. The corpus WARN, unresolved model-semantic/economic questions and repository-wide governance failures remain separate limitations.

## Evidence and private resources

- [Private Kaggle dataset](https://www.kaggle.com/datasets/chaithanyakumara/xauusd-zone-gpu-history-20261027-4d73f5ce), ID `12886266`, validated version **2**.
- [Private GPU notebook](https://www.kaggle.com/code/chaithanyakumara/xauusd-two-year-zone-gpu-scoring-2026-10-27), ID `141109231`, successful version **3**, `COMPLETE`, `NvidiaTeslaT4`.
- Both resources were confirmed `is_private=true`; notebook metadata confirms the dataset source is attached.
- [Measured results, provenance and full local verification](xauusd-history-kaggle-gpu-2026-10-27.json).
- [Local exported history and payload](../../results/research/xauusd_zone_gpu_20261027/payload/).
- [Actual local CPU reference](../../results/research/xauusd_zone_gpu_20261027/cpu_reference.npz).
- [Downloaded GPU per-bar output](../../results/research/xauusd_zone_gpu_20261027/gpu_scores.npz).

The local data outputs remain research artifacts, not a new corpus authority or a promoted model. The GPU result is not a trading-performance claim. Repository-wide construction completion is recorded separately and cannot be declared green while its required checks fail or shared-tree changes remain undeclared.
