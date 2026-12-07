# Why the staged candidates detect few severe delays

Analysis requested by José Nuno Monsanto on 6 December 2026. **Recommendation: revise and re-evaluate locally before VM transfer.** No source/config/model changes or retraining were performed. The three verified frozen artifacts were evaluated by inference only, on reconstructed deterministic development samples. The training sample hash matches the original selection; all three selected artifacts’ saved validation summaries were reproduced to 1e-12. Q4 was not read.

## What the errors show

| Model | Training macro-F1 (in sample) | Validation macro-F1 | Moderate recall | Severe recall | Severe AP | Macro OVR AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| forest | 0.9998 | 0.3417 | 8.47% | 4.11% | 0.0940 | 0.5681 |
| xgboost | 0.6825 | 0.3363 | 6.47% | 3.58% | 0.0992 | 0.5685 |
| lightgbm | 0.7157 | 0.3370 | 7.44% | 3.71% | 0.0948 | 0.5691 |

These large in-sample/generalization gaps show end-to-end overfitting. They do not identify separately how much comes from the supervised LDA representation, classifier capacity, sparse data or feature/subset search. All three are weak on both delayed classes. Most actual severe delays are labelled on time, rather than moderate.

Rows below are actual severe delays; columns are predicted on time / moderate / severe:
- forest: [667, 57, 31] (755 actual severe delays).
- xgboost: [674, 54, 27] (755 actual severe delays).
- lightgbm: [675, 52, 28] (755 actual severe delays).

Severe AP is only 0.094–0.099 against prevalence 0.0755 as a no-skill reference; macro OVR AUC is about 0.568–0.569. The fitted scores therefore have weak validation discrimination, not merely an unfortunate argmax decision boundary. Decision-policy tuning could improve recall at a precision cost, but cannot repair weak ranking. RF validation log loss is 1.913, XGBoost 0.805 and LightGBM 0.877; constant training-class probabilities yield 0.670 on this validation sample. Probability calibration/generalization is also a concern. Calibration alone cannot create predictive information.

Always predicting on time gives accuracy 0.7793 (higher than all three models) and macro-F1 0.29199 (lower than their 0.336–0.342). Macro-F1 0.34 is not a universal chance score; here it represents only a modest gain over this specific majority baseline. On-time F1 is 0.847–0.855, moderate F1 0.097–0.118 and severe F1 0.054–0.060, explaining the low macro average.

## Class imbalance and support

| Population | On time | Moderate | Severe |
| --- | ---: | ---: | ---: |
| Final training, 10,000 rows | 7,881 (78.81%) | 1,386 (13.86%) | 733 (7.33%) |
| Validation, 10,000 rows | 7,793 (77.93%) | 1,452 (14.52%) | 755 (7.55%) |
| Initial screening fit, 996 rows | 797 | 130 | 69 |
| Initial screening holdout, 1,004 rows | 795 | 129 | 80 |

The reservoir preserves prevalence in expectation and does not balance classes. Training uses ordinary unweighted objectives/impurity, and prediction uses each classifier’s default decisions. Macro-F1 ranks candidates but does not alter their fitting loss. Class weighting is absent from both selected settings and current parameter spaces. Learned full-training LDA priors are the empirical proportions, not uniform priors.

Class proportions change only modestly between the reconstructed training and validation samples. Poor 2022 five-fold confirmation (roughly 0.345–0.349 macro-F1) also shows that 2023 drift alone is not the main explanation. The first confirmation fold fits 1,556 rows with only 104 severe examples. Five classifier seeds reuse the same rows; they do not increase minority support or estimate sampling/temporal uncertainty. XGBoost and LightGBM’s selected settings produce identical five-seed validation metrics.

## Selected features and representations

All features below use published schedule/date/carrier/airport information. Arrival hour/minute mean scheduled arrival, not actual arrival. No future arrival outcome is a predictor.

| Model | Selected derived features before projection | Encoded width → fitted LDA output |
| --- | --- | ---: |
| forest | `carrier`, `categorical_day_of_month`, `categorical_month`, `cyclic_arrival_minute`, `destination`, `numeric_day_of_week`, `numeric_departure_hour`, `origin`, `scheduled_duration` | 680 → 2 |
| xgboost | `carrier`, `categorical_arrival_hour`, `destination`, `numeric_arrival_minute`, `numeric_day_of_month`, `numeric_day_of_week`, `numeric_departure_minute`, `numeric_month` | 353 → 2 |
| lightgbm | `carrier`, `categorical_arrival_minute`, `cyclic_arrival_hour`, `cyclic_day_of_month`, `cyclic_day_of_week`, `cyclic_departure_hour`, `cyclic_departure_minute`, `destination` | 394 → 2 |

All three include carrier and destination; only RF includes origin and scheduled duration. None includes distance. XGBoost omits departure hour/time of day and uses departure minute instead; LightGBM omits month, origin, distance and duration. These omissions deserve matched add/drop comparisons, not a conclusion that those quantities are uninformative. Alternative encodings are mixed sensibly under the exclusion rules, but numerical weekday/hour representations retain discontinuities; their selection is empirical rather than proof of superiority.

LDA is a valid fold-fitted alternative and no projection leakage was found in the inspected chronology. For three classes it retains at most two discriminant axes. It can discard nonlinear interactions useful to trees and compress hundreds of carrier/airport/calendar coordinates into a tight bottleneck. This is a plausible contributor, not a proven isolated cause. Its supervised fitting and high-cardinality sparse categories also warrant stronger small-sample generalization checks.

## The search concentrated prematurely

Initial screening had 100 candidates per projection arm, but its 500 candidates used 500 distinct subsets: no subset had a matched comparison across projection arms. The global top-50 promotion then retained:

| Model | LDA all | LDA numeric | PCA numeric | PCA all | No projection |
| --- | ---: | ---: | ---: | ---: | ---: |
| RF | 47 | 3 | 0 | 0 | 0 |
| XGBoost | 47 | 3 | 0 | 0 | 0 |
| LightGBM | 39 | 8 | 2 | 1 | 0 |

All five tuning parents per family were LDA-all recipes. Later rechecks included only 3/1/2 no-projection variants for RF/XGBoost/LightGBM, using hyperparameters selected under LDA; all nine final confirmation candidates were LDA-all. This is not a separately tuned, matched comparison that establishes LDA as best for these tree families. Tiny screening samples plus global pruning and 500-way selection can discard candidates that would improve at greater sample sizes. The local search does not exhaust all compatible feature combinations.

## Hyperparameters: capacity is already substantial

- RF: 100 trees, max_depth=None, min_samples_leaf=1, max_features=sqrt, bootstrap=True. Its nearly perfect in-sample F1 and weak validation strongly support testing larger leaves and bounded depth. More trees alone will not solve the observed generalization gap.
- XGBoost: 400 rounds, depth8, learning_rate0.1, min_child_weight1, subsample1, colsample_bytree1, reg_lambda1. Test shallower trees and stronger regularization before extending the round cap.
- LightGBM: 400 rounds, learning_rate0.2, 31leaves, unlimiteddepth, min_child_samples20, reg_lambda1, colsample_bytree1. Test smaller leaves/depth or larger leaf support and slower learning; fit the round/rate trade-off chronologically.

The current spaces already expose several useful regularizers, but only 30 RF or 40 booster trials per survivor were evaluated (complete finite grid sizes144/648/324). They omit class weights; LightGBM’s current space does not vary max_depth/min_child_weight or row subsampling. Baselines motivate starting points, not optimal settings for these flights. Do not equate paper-backed baselines with validated fit to this dataset.

## The 10,000-row cap

The archives contain 6,532,003 eligible valid-predictor 2022 flights and 5,018,044 eligible validation flights; final training used only about 0.153% of eligible 2022 flights. Its 733 severe examples are spread over a full year, 308 origin airports, 307 destinations and17 carriers. Average counts hide much sparser routes/airports/months. The 2,000-row screening cap is an especially severe bottleneck because only69 severe examples actually fit each initial classifier.

Increasing only final refit size cannot recover feature/projection combinations already rejected during screening. Test learning curves and increase screening/search fidelity too. At unchanged prevalence, 50k/100k training rows would contain roughly3,665/7,330 severe examples; these are projections, not measured future samples. More rows are plausible help but not a demonstrated cure until learning curves are measured. Keep validation prevalence natural; its755 severe examples already make the observed3.6–4.1% recall a real problem, not an absence of positives.

Memory matters: with the current selected encoded widths, the dense matrix+covariance lower bound at100k is522MiB RF /270MiB XGB /302MiB LGB, above the256MiB per-transform cap before additional solver workspaces. RF also exceeds256MiB at50k. Profile larger dense arms, adjust concurrency/limits deliberately, and keep unprojected tree input sparse. The previous2.81GiB peak at10k does not establish safety at10×rows and8workers.

## Recommended next local experiment (proposal only)

1. Preserve matching subsets across no-projection/PCA/LDA alternatives and retain a minimum number from each arm through promotion/tuning. Include a broad compatible feature anchor with carrier, origin, destination, duration/distance, calendar and scheduled clocks. Keep all valid subsets eligible and the semantic encoding exclusions. Confirm omission effects with matched add/drop comparisons.
2. Add a common fold-local weighting policy: unweighted versus inverse-frequency balanced, optionally a softer square-root weighting alternative later. Recompute from each training fold only; do not balance validation/test. RF/LightGBM support class weights; XGBoost needs per-example multiclass sample weights, not a binary scale_pos_weight shortcut. Full-training inverse-frequency examples are on_time0.423, moderate2.405, severe4.548; these are not fixed cross-fold constants. Weighting changes probability interpretation, so assess calibration and precision as well as recall.
3. Run a small controlled learning-curve pilot before another broad search. A concrete budget is3families ×2projectionarms(none/LDA-all) ×2weightpolicies ×3trainingcaps(10k/50k/100k) ×3chronologicalfolds ×1seed =108fits, using a fixed compatible feature recipe and fixed baseline parameters within each family. Optionally add a second broad-feature anchor for216fits total. This isolates effects within each family; it is not a final feature/parameter search. Dense profiling/admission is a prerequisite. Use nested deterministic samples and shared fold date boundaries across sizes, not changing temporal windows under the learning curve.
4. After the pilot, select feature recipes and regularized hyperparameters per family on2022 chronology, retain five final seed runs, and validate frozen candidates on2023. If raising the staged sample limits, raise the training reservoir cap too; current final/validation max_per_split is coupled. Consider separate declared training/validation caps rather than accidentally raising both.
5. Persist final per-class reports, matrices, AP/ROC, log loss/calibration and subgroup support; define meaningful recall/precision acceptance criteria before exporting/promoting. Current selection.minimum is empty: contract integrity passing is not a predictive-quality gate. Threshold/calibration tuning, if needed, belongs inside2022 training chronology and must be frozen before held-out evaluation. Weak AP means threshold changes alone are unlikely to suffice.

Keep Q4 untouched while redesigning. The inspected2023 data is iterative validation evidence; do not call it a pristine independent test after this diagnosis. VM selection of a winner also makes its Q4 score selection evidence, as already documented. This analysis authorizes no model/config edits, retraining, publication or transfer.

## Evidence and primary documentation

- [Exact inference diagnostics](diagnostics.json), [deterministic search reconstruction](search-diagnostics.json), [frozen settings and all seed scores](results.json), [original run report](REPORT.md).
- [scikit-learn LDA](https://scikit-learn.org/stable/modules/generated/sklearn.discriminant_analysis.LinearDiscriminantAnalysis.html): class-prior defaults and maximum discriminant dimensions.
- [scikit-learn random forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html): class weights and tree-size controls.
- [LightGBM classifier](https://lightgbm.readthedocs.io/en/v4.6.0/pythonapi/lightgbm.LGBMClassifier.html): multiclass class_weight and probability-calibration caveat.
- [XGBoost classifier API](https://xgboost.readthedocs.io/en/stable/python/python_api.html): fit-time sample_weight support.
