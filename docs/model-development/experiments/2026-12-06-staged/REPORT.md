# Full configured staged experiment — 6 December 2026

Requested by José Nuno Monsanto. **Completed and verified locally.**

All 21 official BTS development archives (all 2022 and January–September2023) were downloaded and independently rehashed. Q4 2023 was excluded. The complete configured staged search used XGBoost, LightGBM and random forest, all eligible compatible feature combinations in its sampling universe, all five projection arms and five final seeds 42–46. This bounded search does not exhaust all 591,871 valid feature subsets.

## Runtime and execution

- Wall time: **31min10.21s**, including both archive scans, selection, final refits, validation and export; download time excluded.
- Search-stage timed calls: **16min9.64s**.
- **4,185 search fits +15 final refits =4,200 classifier fits**, below the4,350 cap.
- Fifteen validation inference evaluations;4216 completed checkpoint tasks (including selection evidence).
- CPU 8 workers × 1 thread; peak process-tree RSS**2.815GiB**, PSS**2.354GiB**, sampled every second.
- Shared final training sample: 10,000 eligible2022 rows; configured validation cap 10,000, shared across seeds. This run does not train on every raw flight.
- Each random-forest tuning branch stopped at30 trials for plateau, saving150 fits. Other families reached40 trials (some labelled plateau at that same cap).

## Validation results

| Family | Selected seed | Selected macro-F1 | Five-seed mean ± sample SD | Selected severe-delay recall |
| --- | ---: | ---: | ---: | ---: |
| forest | 44 | 0.341692 | 0.339887 ± 0.002078 | 4.11% |
| xgboost | 42 | 0.336346 | 0.336346 ± 0.000000 | 3.58% |
| lightgbm | 42 | 0.337046 | 0.337046 ± 0.000000 | 3.71% |

All three selected LDA over the full encoded matrix (2 components), with robust numeric scaling. XGBoost and LightGBM returned identical validation metrics across all five seeds under their selected deterministic CPU settings; ties selected seed 42. Random forest selected seed 44. Full parameters, derived features, hashes and all 15 seed scores are in [results.json](results.json); search timings and recipe details are in [selection-summary.json](selection-summary.json).

**Predictive quality remains weak**, especially severe-delay recall(3.6–4.1%). High overall accuracy does not establish useful delay detection. These are selection validation scores, including seed selection; Q4 is untouched and no independent final performance claim is made.

## Artifacts and verification

Full local evidence and15 model blobs: `artifacts/staged-full-2026-12-06`.
Verified transfer directory with exactly3 selected model blobs: `artifacts/staged-full-2026-12-06/vm-candidates/3eb2d5d4f3e87c2ce4081acf65272084441058c9a98c242f193d068529f24a1a`.

Both full and selected-only bundles passed the source contract verifier (configuration, feature legality, five-seed summaries, selected-seed ranking, validation evidence and file hashes), without deserializing predictors. All15 local runs remain available for inspection; the thin bundle also retains all-five validation metadata. No VM transfer, VM testing, MLflow publication, commit or push occurred.

The notebook’s top-k scoring export and manual raw shortlist interface were removed; descriptive distribution/association/correlation/encoding/subgroup cells and saved outputs were preserved. New notebook regression1passed; related feature/training suite293passed/1skipped; lint and whitespace checks passed. The full notebook was not re-executed: the actual complete experiment ran once through the shared CLI.

Input hashes: [development-inputs.json](development-inputs.json). Source/runtime/config identity: [run-identity.json](run-identity.json). Raw rows and model weights remain ignored local artifacts; narrative evidence uses portable repository-relative paths.

Follow-up: [performance diagnosis and proposed next experiments](ANALYSIS.md), including exact frozen-candidate confusion matrices, class supports and training/validation gaps. No retraining or candidate changes in this analysis.
