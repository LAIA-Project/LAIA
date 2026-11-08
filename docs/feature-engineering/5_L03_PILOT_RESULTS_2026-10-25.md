# L03 safe-feature pilot results — 25 October 2026

Requester: **jnmonsanto**. This is a bounded January-only development experiment, not final-test or production evidence.

[Source notebook (current path)](../../notebooks/01_flight_feature_analysis.ipynb) and [method/selection protocol](4_L03_FEATURE_EXPERIMENTS.md). Executed copy, 45 figures, screening CSVs, comparison CSV and complete JSON evidence: `artifacts/feature-experiments-20261025-182902-895963`. Original pre-effect-label-correction execution is retained separately for provenance; this report uses the corrected final run. The current notebook is feature-only; these historical results do not describe its current execution.

## Population and limits

Training: 2,000 seeded reservoir-sampled eligible flights from January 2022. Validation: 2,000 from January 2023. Same common eight-field population and identical records for every configuration. Original two source ZIPs are pinned by SHA-256 in the experiment evidence. Population counts reconcile 1,076,739 raw flights; 503,528 training and 527,197 validation records have valid predictors. Other rows are eligibility exclusions or the single invalid training predictor, as recorded in the counts. No final-test partitions were supplied. Default notebook supports the full 21-month development archive set, but that broader experiment was not executed here.

Constant January month/year variables cannot establish annual seasonality or year trends. No performance differences have confidence intervals yet; day-block uncertainty and larger temporal samples remain necessary before selecting a final procedure. Sparse categorical chi-square expected counts are exposed, and all p-values remain exploratory under flight dependence.

## Completed analyses

- 13 training feature-distribution figures: numeric violins/constant point marks plus nominal carrier/origin/destination proportions. No arbitrary numeric airport encoding.
- Training Kruskal–Wallis H/eta²_H and categorical chi-square/Cramer’s V, BH-FDR, thresholds/effect sizes and selected feature names for each encoding.
- Per-feature ROC-AUC using a chronological inner split within training, with constant/unsupported features marked unavailable.
- PCA scree/cumulative variance/loadings, 95% and two-component alternatives; LDA up to two components; categorical branches retained.
- 72 successful runs: four encodings × six representations × three models. 45 PNG figures total, including per-class OvR ROC comparisons. No failed runs or automatic model export/promotion.

## Selection evidence

| Encoding | H/FDR + effect-selected features | Inner-AUC-selected features |
| --- | --- | --- |
| numeric | carrier, day_of_month, destination | day_of_week, destination, origin |
| textual | carrier, day_of_month, day_of_week, departure_hour, destination | departure_hour, destination, origin |
| cyclical | carrier, day_of_month_cos, day_of_month_sin, destination | day_of_month_cos, day_of_month_sin, day_of_week_cos, day_of_week_sin, departure_time_cos, departure_time_sin, destination, origin |
| cyclical_with_arrival | carrier, day_of_month_cos, day_of_month_sin, destination | arrival_time_cos, arrival_time_sin, day_of_month_cos, day_of_month_sin, day_of_week_cos, day_of_week_sin, departure_time_cos, departure_time_sin, destination, origin |

These are generated training-only subsets, not accepted final production features. Keep/drop decisions must consider the full-feature reference and outer validation behavior. Cyclic coordinate pairs are retained together.

## Top pilot validation results

| Configuration | Macro-F1 | Macro OvR AUC | Severe recall |
| --- | ---: | ---: | ---: |
| numeric/pca_95/tree | 0.3536 | 0.5533 | 0.0793 |
| cyclical_with_arrival/pca_95/tree | 0.3466 | 0.5224 | 0.1098 |
| cyclical_with_arrival/auc_selected/tree | 0.3327 | 0.5515 | 0.0427 |
| cyclical/all/tree | 0.3309 | 0.5373 | 0.0000 |
| numeric/h_selected/tree | 0.3291 | 0.5190 | 0.0000 |
| cyclical_with_arrival/lda_2/tree | 0.3285 | 0.5273 | 0.0305 |

Dummy validation macro-F1: **0.2939**. The provisional leader is **numeric/pca_95/tree**, with macro-F1 **0.3536**. This is a sample-specific validation ranking; severe-delay performance remains weak and the result is not a production-quality claim.

## Verification

Full local suite: **148 passed, 3 existing Docker checks skipped**. New tests protect FDR/effect conventions, chronological inner AUC, legal representation state, train-only scaling, serialized/API parity, independence from validation labels and refusal of final-test dates as comparison inputs. Fresh-kernel synthetic execution and corrected real pilot notebook completed. Source notebook retains no outputs; the executed artifact contains figures/tables. Final code/notebook hashes match the saved run evidence. Existing staged index and tracked flags are unchanged. No API schema changes, Git staging/commit/push, remote experiment publication or deployment occurred.
