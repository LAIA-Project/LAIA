# Completed compact study compared with the previous staged run

Requested by José Nuno Monsanto on 6 December 2026. **Both complete local bundles and their selected-only transfer bundles verified.** No new training, predictor deserialization, Q4 evaluation, VM transfer or MLflow publication in this comparison.

## Primary comparison: mean over five final seeds

Identical natural validation sampling provenance: all 21 development archive contents, sorted iterator/sampler source, feature contract, seed 42 and cap 10,000 match. Supports match: 7,793 on-time, 1,452 moderate and 755 severe flights. Input argument order differs, but the iterator sorts paths. Python and numeric/booster library versions match. The overall runtime/source identity intentionally differs because weighted compact fitting was implemented. The same row sample follows deterministically from matching inputs and sampler settings; no independent per-flight ID file was archived.

| Family | Old macro-F1 | Compact macro-F1 | Absolute gain | Old severe recall | Compact severe recall | Gain (percentage points) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| forest | 0.339887 | 0.370414 | +0.030527 | 4.03% | 49.22% | +45.19 |
| xgboost | 0.336346 | 0.379397 | +0.043050 | 3.58% | 40.66% | +37.09 |
| lightgbm | 0.337046 | 0.374122 | +0.037076 | 3.71% | 39.07% | +35.36 |

RF macro-F1 sample SD decreased from 0.002078 to 0.001052; severe-recall SD changed from 0.241 to 0.582 percentage points. The two boosters give identical metrics across their five seeds under the selected deterministic settings (SD 0); this is not evidence of zero generalization uncertainty.

## Actual validation-selected VM candidates

| Family | Old→new seed | Old→new macro-F1 | Old→new severe recall | Severe true positives, old→new (of 755) |
| --- | --- | --- | --- | --- |
| forest | 44→43 | 0.341692→0.371433 | 4.11%→49.01% | 31→370 |
| xgboost | 42→42 | 0.336346→0.379397 | 3.58%→40.66% | 27→307 |
| lightgbm | 42→42 | 0.337046→0.374122 | 3.71%→39.07% | 28→295 |

XGBoost has the highest compact macro-F1; random forest has the highest severe recall. All 15 local runs remain available. Full per-seed values and both comparison bases are in [comparison.json](comparison.json), [comparison.csv](comparison.csv) and [per-seed.csv](per-seed.csv).

## Trade-offs: improved detection, still many false alarms

| Family (selected artifact) | Severe precision old→new | Any-delay precision old→new | Any-delay recall old→new | Accuracy old→new | Severe AP old→new |
| --- | --- | --- | --- | --- | --- |
| forest | 11.44%→11.90% | 29.42%→29.85% | 12.14%→67.65% | 73.04%→50.77% | 0.0940→0.1322 |
| xgboost | 13.85%→12.06% | 30.10%→29.78% | 9.29%→63.62% | 74.38%→52.72% | 0.0992→0.1324 |
| lightgbm | 9.69%→11.69% | 29.31%→29.23% | 11.10%→62.89% | 73.38%→52.11% | 0.0948→0.1319 |

Approximately 88% of compact severe alerts are not actually severe. Some are moderate delays; many are on-time flights. RF flags 3,110 flights severe, catching 370; XGBoost flags 2,545/catches 307; LightGBM flags 2,524/catches 295. The shift toward predicting minority classes improves macro-F1 and recall while reducing majority accuracy. Severe AP improves to ~0.132 (prevalence reference 0.0755) and macro OVR AUC to ~0.631–0.645, so ranking improved too, but remains modest.

Probability quality is not solved: selected log losses are 1.0635/1.0180/1.0213 for RF/XGB/LGB versus 0.6698 for the previously computed constant-training-prior reference on this validation sample. Weighting/balancing alters probability calibration; these artifacts have not been recalibrated or threshold-tuned here. The run is a research improvement, not evidence that a deployable false-alarm/recall operating point has been approved. Minimum validation floors remain empty in the declared experiment.

## Chosen recipes and training populations

All quantities are retained; no year, PCA or LDA predictor projection. Calendar style applies jointly to month, weekday and day of month; numeric/categorical clock styles encode both hour and minute, while time_of_day is a single cyclic sin/cos pair.

| Family | Calendar | Departure | Arrival | Training policy | Final rows and support |
| --- | --- | --- | --- | --- | --- |
| forest | cyclic | numeric | numeric | class_balanced | 49998: {'moderate_delay': 16666, 'on_time': 16666, 'severe_delay': 16666} |
| xgboost | numeric | time_of_day | time_of_day | class_weighted | 50000: {'moderate_delay': 7025, 'on_time': 39511, 'severe_delay': 3464} |
| lightgbm | numeric | categorical | time_of_day | class_weighted | 50000: {'moderate_delay': 7025, 'on_time': 39511, 'severe_delay': 3464} |

**forest parameters:** `{"bootstrap": true, "max_depth": 14, "max_features": "sqrt", "min_samples_leaf": 5, "n_estimators": 200, "n_jobs": 1}`.

**xgboost parameters:** `{"colsample_bytree": 1.0, "device": "cpu", "learning_rate": 0.1, "max_depth": 5, "min_child_weight": 5, "n_estimators": 100, "n_jobs": 1, "reg_lambda": 5.0, "tree_method": "hist"}`.

**lightgbm parameters:** `{"device_type": "cpu", "learning_rate": 0.1, "max_depth": -1, "min_child_samples": 20, "min_child_weight": 1.0, "n_estimators": 100, "n_jobs": 1, "num_leaves": 15, "reg_lambda": 1.0}`.

RF now sees 16,666 distinct severe flights in its balanced final sample, versus 733 in the old natural 10,000-sample. The weighted boosters see 3,464 severe examples among 50,000 natural records. These sample increases, restored predictor quantities, projection removal, weighted/balanced fitting, stronger regularization and different 2022 selection windows all changed together. No causal claim that imbalance alone caused the old overfitting, or that removing LDA alone produced the gains, follows. Final in-sample training scores were not computed in this comparison, so elimination of overfitting is not established.

## Completion and compute evidence

- Compact journal: 2026-12-06T22:21:58.049655+00:00→22:49:44.467759+00:00: **27min46.42s**. This excludes work before journal creation and is not an external process-wall monitor.
- **975 classifier fits**, 960 screen/grid + 15 final refits; 15 validation inference; 991 completed ledger tasks. All 960 fold reports are evaluated; SQLite quick_check is ok.
- Previous run: 4,200 fits. Fit count reduced **76.8%**. Comparable previous journal interval was 31min7.70s (old external supervisor wall 31min10.21s); journal elapsed decreased ~10.8%, not 76.8%, because scanning, larger final samples and other overhead remain.
- Timed search calls: compact 646.03s versus staged 969.64s. Both use the same 8-worker × 1-thread CPU policy; actual compact peak RSS was not externally measured. Admission reservations must not be presented as memory measurements.
- No interrupted/resumed sessions or failed fold reports were observed in the completed compact ledger.

## Artifacts and reproducibility

Local run: `artifacts/compact-full-2026-12-06`.
Selected-only directory: `artifacts/compact-full-2026-12-06/vm-candidates/db48515ba8d48e36d6824b0881114ad6c3756530a6161883a5fbd91e64a0a67f`.

Both full and selected-only contracts pass against their own reviewed experiment configurations and the unchanged feature contract. Checks cover score means/SD/seed selection, frozen encoding/parameters, class-count audit and blob hashes; 15 local/3 transfer blobs are present. No model files or checkpoint contents were modified. Input hashes/source-runtime identity and compact policy are preserved in [run-identity.json](run-identity.json) and [selection-summary.json](selection-summary.json); [results.json](results.json) contains the compact model settings, reports and all 15 seed summaries. Original artifacts remain ignored local data.

The 2023 validation has been inspected repeatedly and selects seed artifacts; these are validation/model-selection results, not an independent final test. Q4 remains untested by this study/comparison. The broader dataset history includes earlier Q4 analysis, as already disclosed in the README. No VM transfer, MLflow promotion, commit or push occurred. No application source or experiment configuration changed, and no new training/tests were necessary: verification used artifact contracts, JSON/CSV consistency, ledger integrity and arithmetic checks.
