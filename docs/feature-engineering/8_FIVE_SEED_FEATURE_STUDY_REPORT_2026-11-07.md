# Five-seed flight feature study — detailed report

- **Study date:** 2026-11-07
- **Requester:** jnmonsanto
- **Scope:** date encoding, scheduled departure-clock encoding, numeric scaling, and conditional feature-group ablations for the logistic-regression baseline.
- **Study-time status:** development-only validation evidence; no feature recipe was approved or frozen by the study itself.

**Later explicit decision, 2026-11-07:** jnmonsanto selected the aggregate leader
`categorical/categorical/robust` as the frozen baseline for training and the
Delivery/MLflow/Staging chain. See the
[frozen configuration specification](9_FROZEN_BASELINE_CONFIGURATION.md).
The study conclusions below remain historical evidence; this later operational
choice does not remove their uncertainty or establish new performance results.

## Executive findings

The study compared 36 prespecified date × clock × scaler configurations on five chronological folds within 2022, repeated with five independent reservoir-sampling seeds (42–46) and a 10,000-row cap per split.

- The highest across-seed mean macro-F1 was **0.318135** for `categorical/categorical/robust`. It led only **2/5** seeds.
- The second-ranked configuration, `categorical/categorical/maxabs`, scored **0.318056**. The difference is **0.000079**, versus a between-seed sample SD of **0.006351** for the leader. This is not a practically persuasive or stable win.
- Four different date/clock/scaler configurations led the five individual seeds.
- The aggregate leader's mean severe-delay recall was **1.16%**. The top macro-F1 is therefore not evidence of an adequate severe-delay detector.
- Adding scheduled arrival to each seed's selected reference improved mean macro-F1 in **5/5** seeds (**+0.004011** average), but the paired fold result was positive in only **20/25** folds. This is promising follow-up evidence, not proof that arrival should be frozen into the feature set.
- The no-scaling ablation did not converge in any seed. The other nine ablations completed in all five.

**Decision:** retain the feature candidates as hypotheses and continue prespecified development-only evaluation. Do not adopt `categorical/categorical/robust`, scheduled arrival, or any other complete recipe as the production choice based on this study.

## Question and interpretation

The narrow question was whether date representation, flight-clock representation, and numeric scaling changed the performance of one fixed logistic classifier, and whether removing individual raw feature groups or adding scheduled arrival changed the result. It was not a comparison of model families, an unrestricted hyperparameter search, a final test, or a production approval.

Candidate order is based only on the unweighted mean of the five chronological-fold **macro-F1** scores. Macro-F1 weights the three classes equally. Delay precision/recall, severe-class precision/recall, accuracy, and confusion matrices are retained as diagnostics; no minimum quality thresholds were introduced in this notebook study.

The user-provided/tagged [`experiments.py`](../../laia_flights/experiments.py) supplied the shared experiment fit helper used by this historical workflow. Its older `run_comparison` function was a separate profile/representation/model comparison that included PCA/LDA and tree models; those candidates were **not** in this five-seed factorial study. The grid and conditional ablations below were defined by `feature_study.py`, subsequently retired during the [feature-only notebook migration](11_FEATURE_ONLY_NOTEBOOK.md). The historical notebook ran them on the 2022 sample; the current notebook no longer does.

## Data, eligibility, and protected periods

The full monthly manifest was validated; the experiment passed only the **21 pre-Q4 archives** to the development sampler. The valid-predictor source populations recorded in each run were:

| Period | Eligible valid-predictor rows | Cancelled | Diverted | Invalid predictor | Invalid arrival-delay label |
|---|---:|---:|---:|---:|---:|
| 2022 training period | 6,532,003 | 181,286 | 15,826 | 9 | 1 |
| January–September 2023 reporting period | 5,018,044 | 82,674 | 14,039 | 2 | 1 |
| Total raw rows in the 21 input archives | 11,843,885 | — | — | — | — |

Each seed independently sampled at most **10,000 rows from 2022** and at most **10,000 rows from January–September 2023**. The reporting-period sample was not used to select the feature configuration; the notebook's manual outer-report gate remained closed. Candidate selection used only the 2022 sample.

The three labels are `on_time`, `moderate_delay`, and `severe_delay`, using the project thresholds (<15, 15–<60, and ≥60 minutes of arrival delay respectively). Cancelled/diverted flights and records without eligible labels or common valid predictor inputs were excluded by the existing sampler.

**Q4 boundary:** the five executions did not read October–December 2023 archive contents and every per-seed evidence file records `test_evaluated=false`. This statement is specific to this experiment. Q4 had already been opened in a separate, earlier holdout evaluation; it is not an untouched test set and must not be used to select or revise features. See the [separate holdout report](6_L03_HOLDOUT_TEST_RESULTS_2026-11-07.md).

## Prespecified experiment

### Common candidate inputs

The fixed raw inputs were:

- Nominal categories: operating carrier (`OP_UNIQUE_CARRIER`), origin airport (`ORIGIN`), destination airport (`DEST`).
- Numeric schedule/route quantities: scheduled elapsed duration (`CRS_ELAPSED_TIME`) and distance (`DISTANCE`).
- Calendar representation derived from `FL_DATE`.
- Scheduled departure clock derived from `CRS_DEP_TIME`.

The sampler used the common complete-input population including valid scheduled-arrival clocks, so arrival/no-arrival ablation comparisons use the same sampled rows. Scheduled arrival (`CRS_ARR_TIME`) was excluded from the 36-candidate main grid and added only in the conditional `with_arrival` ablation.

### Date and clock representations

The candidate names use `date_encoding/clock_encoding/scaler`.

| Factor | Candidate | Transformation |
|---|---|---|
| Date | `numeric` | Numeric month, day of month, and weekday components. |
| Date | `categorical` | Categorical month, day of month, and weekday components. |
| Date | `cyclic` | Sine/cosine coordinates for calendar month, day of month, and weekday, using their calendar periods (12 months, actual days in month, and 7 weekdays). |
| Date | `cyclic_trend` | The same calendar cycles plus an ordinal day index from 2022-01-01. It is not Unix epoch time. |
| Clock | `numeric` | Numeric hour and minute components. |
| Clock | `categorical` | Categorical hour and minute components. |
| Clock | `cyclic` | Sine/cosine coordinates of minute-of-day with a period of 1,440 minutes. |

Year was omitted from the study encodings because it is constant in the 2022 selection data. HHMM is parsed as hour and minute rather than decimal arithmetic. Origin/departure and destination/arrival times retain their airport-local interpretation. Applying the same clock encoding to both local clocks does **not** convert them to the same instant or justify epoch subtraction; timezone, daylight-saving, and rollover information would be required for that.

### Scaling, encoding, and classifier

Each of the three scalers was compared with every date/clock pair:

- `standard`: `StandardScaler` (training-fold mean and standard deviation).
- `robust`: `RobustScaler` (training-fold median and interquartile range).
- `maxabs`: `MaxAbsScaler` (training-fold maximum absolute value).

The selected scaler is applied to numeric coordinates, including cyclic sine/cosine coordinates. Nominal categories use a fold-fitted one-hot vocabulary in a separate sparse branch and are not scaled. The vocabulary and scaler are refit from the training side of each fold only.

The resulting grid is 4 date encodings × 3 clock encodings × 3 scalers = **36 candidates**. All use the logistic classifier configured as `LogisticRegression(max_iter=1500, random_state=42)` in the shared fit helper. The classifier and its hyperparameters were not tuned in this experiment; the reservoir seed changes the sample, not the classifier's random state.

### Chronological validation and ranking

Within each run, 2022 sampled distinct dates were divided into six near-equal chronological blocks. The first block seeds training; folds 1–5 validate on blocks 2–6, respectively, and train on all earlier blocks. Dates do not cross a fold boundary, all candidates share the same fold assignments, and both sides of each fold must contain all three classes. The windows are:

| Fold | Training ends | Validation dates |
|---:|---|---|
| 1 | 2022-03-01 | 2022-03-02–2022-05-01 |
| 2 | 2022-05-01 | 2022-05-02–2022-07-01 |
| 3 | 2022-07-01 | 2022-07-02–2022-08-31 |
| 4 | 2022-08-31 | 2022-09-01–2022-10-31 |
| 5 | 2022-10-31 | 2022-11-01–2022-12-31 |

The five reservoir seeds were prespecified as **42, 43, 44, 45, 46**. The mean is the unweighted arithmetic mean of the five fold scores. Exact ties are broken by candidate name. The fold SD reported below is the population SD across those five folds; the across-seed SD is the sample SD across the five reservoir runs. Neither is a confidence interval.

After each run's grid winner was selected, ten conditional variants were evaluated on the same rows/folds: the reference, one removal for each of carrier/origin/destination/distance/scheduled duration/calendar/departure clock, scheduled arrival added, and numeric scaling removed. These are individual conditional ablations, not causal effects; separate removal scores must not be combined into a new feature recipe without evaluating that combined recipe.

Training-only association tests, effect sizes, BH-adjusted q-values, and inner chronological univariate AUCs were recorded as diagnostics. They were not automatic keep/drop criteria. This report does not treat them as independent evidence of feature usefulness.

## Results by reservoir seed

The table gives each seed's highest-ranked complete candidate. The metric columns are the fold means for that seed's selected candidate; fold-to-fold macro-F1 SD is also shown. Delay precision/recall treat both `moderate_delay` and `severe_delay` as delayed; severe precision/recall refer only to `severe_delay`.

| Seed | Leading date / clock / scaler | Macro-F1 | Fold SD | Delay precision | Delay recall | Severe precision | Severe recall | Accuracy |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 42 | categorical / categorical / robust | 0.321590 | 0.023146 | 0.309693 | 0.067514 | 0.106934 | 0.014295 | 0.764431 |
| 43 | categorical / cyclic / robust | 0.317650 | 0.011839 | 0.429801 | 0.046322 | 0.208889 | 0.011484 | 0.774372 |
| 44 | numeric / categorical / MaxAbs | 0.315451 | 0.007671 | 0.348869 | 0.045686 | 0.114286 | 0.006026 | 0.770859 |
| 45 | categorical / categorical / robust | 0.327189 | 0.019266 | 0.341675 | 0.076742 | 0.061457 | 0.008534 | 0.769221 |
| 46 | numeric / categorical / standard | 0.313035 | 0.018817 | 0.280622 | 0.028062 | 0.104167 | 0.017763 | 0.779702 |

The selected candidate's five fold macro-F1 scores, in chronological order:

| Seed | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |
|---:|---:|---:|---:|---:|---:|
| 42 | 0.346553 | 0.346723 | 0.297320 | 0.324509 | 0.292844 |
| 43 | 0.301623 | 0.337515 | 0.313021 | 0.321762 | 0.314330 |
| 44 | 0.319382 | 0.321958 | 0.315880 | 0.319429 | 0.300606 |
| 45 | 0.303676 | 0.328146 | 0.352864 | 0.343493 | 0.307768 |
| 46 | 0.291710 | 0.333382 | 0.317803 | 0.332018 | 0.290264 |

These are selected-winner scores and therefore should not be read as an unbiased score for a configuration chosen before seeing the folds. Across the five runs the winner changes, and even the winning candidates have material chronological-fold variation.

## Complete 36-candidate ranking

All rows below succeeded in all five seeds. The table shows each candidate's five mean fold macro-F1 scores, aggregate mean, between-seed sample SD, min–max range, number of individual seed wins, and mean severe-delay recall across seeds. Values are rounded for display; the evidence CSV retains full precision.

| Rank | Date / clock / scaler | Mean macro-F1 | Seed SD | Range | Seed wins | Mean severe recall | Seed 42 | Seed 43 | Seed 44 | Seed 45 | Seed 46 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `categorical/categorical/robust` | 0.318135 | 0.006351 | 0.311026–0.327189 | 2/5 | 1.16% | 0.32159 | 0.31652 | 0.31435 | 0.32719 | 0.31103 |
| 2 | `categorical/categorical/maxabs` | 0.318056 | 0.005622 | 0.312269–0.326465 | 0/5 | 1.23% | 0.32067 | 0.31637 | 0.31451 | 0.32647 | 0.31227 |
| 3 | `categorical/categorical/standard` | 0.317916 | 0.006070 | 0.310980–0.327013 | 0/5 | 1.11% | 0.32017 | 0.31662 | 0.31479 | 0.32701 | 0.31098 |
| 4 | `numeric/categorical/standard` | 0.313516 | 0.004428 | 0.308492–0.320050 | 1/5 | 1.08% | 0.32005 | 0.30849 | 0.31521 | 0.31080 | 0.31304 |
| 5 | `numeric/categorical/robust` | 0.313392 | 0.004439 | 0.308466–0.320122 | 0/5 | 1.08% | 0.32012 | 0.30847 | 0.31490 | 0.31087 | 0.31260 |
| 6 | `categorical/cyclic/robust` | 0.313226 | 0.008555 | 0.303761–0.324139 | 1/5 | 1.01% | 0.31515 | 0.31765 | 0.30543 | 0.32414 | 0.30376 |
| 7 | `categorical/cyclic/standard` | 0.313111 | 0.008399 | 0.303779–0.323875 | 0/5 | 1.01% | 0.31520 | 0.31721 | 0.30549 | 0.32388 | 0.30378 |
| 8 | `numeric/categorical/maxabs` | 0.313073 | 0.004708 | 0.307700–0.319652 | 1/5 | 1.03% | 0.31965 | 0.30770 | 0.31545 | 0.30979 | 0.31277 |
| 9 | `cyclic/categorical/maxabs` | 0.312594 | 0.003007 | 0.309507–0.316088 | 0/5 | 1.02% | 0.31218 | 0.31609 | 0.30993 | 0.31527 | 0.30951 |
| 10 | `categorical/numeric/robust` | 0.312594 | 0.007202 | 0.304658–0.321480 | 0/5 | 1.02% | 0.31798 | 0.31229 | 0.30656 | 0.32148 | 0.30466 |
| 11 | `categorical/numeric/standard` | 0.312559 | 0.006770 | 0.305142–0.320769 | 0/5 | 1.00% | 0.31758 | 0.31271 | 0.30659 | 0.32077 | 0.30514 |
| 12 | `categorical/cyclic/maxabs` | 0.312357 | 0.007217 | 0.303820–0.320056 | 0/5 | 1.00% | 0.31521 | 0.31709 | 0.30560 | 0.32006 | 0.30382 |
| 13 | `categorical/numeric/maxabs` | 0.311701 | 0.007021 | 0.304072–0.320309 | 0/5 | 0.91% | 0.31676 | 0.31192 | 0.30544 | 0.32031 | 0.30407 |
| 14 | `cyclic/categorical/robust` | 0.310581 | 0.003910 | 0.305817–0.316222 | 0/5 | 0.84% | 0.30893 | 0.31622 | 0.30582 | 0.31231 | 0.30962 |
| 15 | `cyclic/categorical/standard` | 0.310362 | 0.004647 | 0.305463–0.317285 | 0/5 | 0.84% | 0.30718 | 0.31728 | 0.30546 | 0.31229 | 0.30959 |
| 16 | `numeric/numeric/standard` | 0.309882 | 0.004676 | 0.303281–0.315758 | 0/5 | 0.93% | 0.31576 | 0.30785 | 0.31042 | 0.31210 | 0.30328 |
| 17 | `numeric/numeric/robust` | 0.309874 | 0.004432 | 0.303809–0.315758 | 0/5 | 0.93% | 0.31576 | 0.30785 | 0.31040 | 0.31155 | 0.30381 |
| 18 | `numeric/cyclic/standard` | 0.309824 | 0.003385 | 0.306390–0.313438 | 0/5 | 0.98% | 0.31296 | 0.30985 | 0.30639 | 0.31344 | 0.30649 |
| 19 | `numeric/cyclic/robust` | 0.309707 | 0.003498 | 0.305962–0.313398 | 0/5 | 0.98% | 0.31295 | 0.30980 | 0.30643 | 0.31340 | 0.30596 |
| 20 | `numeric/cyclic/maxabs` | 0.309406 | 0.002513 | 0.306708–0.313450 | 0/5 | 0.95% | 0.31345 | 0.30945 | 0.30814 | 0.30928 | 0.30671 |
| 21 | `numeric/numeric/maxabs` | 0.309249 | 0.005126 | 0.303140–0.317229 | 0/5 | 0.84% | 0.31723 | 0.30787 | 0.31002 | 0.30798 | 0.30314 |
| 22 | `cyclic/cyclic/maxabs` | 0.307650 | 0.004425 | 0.302888–0.312176 | 0/5 | 0.76% | 0.30741 | 0.31207 | 0.30289 | 0.31218 | 0.30371 |
| 23 | `cyclic/numeric/maxabs` | 0.306713 | 0.003442 | 0.301083–0.310441 | 0/5 | 0.68% | 0.30798 | 0.31044 | 0.30705 | 0.30701 | 0.30108 |
| 24 | `cyclic/cyclic/standard` | 0.306355 | 0.005687 | 0.300063–0.313448 | 0/5 | 0.62% | 0.30333 | 0.31345 | 0.30006 | 0.31120 | 0.30374 |
| 25 | `cyclic/cyclic/robust` | 0.306135 | 0.005576 | 0.300013–0.312797 | 0/5 | 0.62% | 0.30284 | 0.31280 | 0.30001 | 0.31124 | 0.30378 |
| 26 | `cyclic/numeric/standard` | 0.305433 | 0.003358 | 0.301720–0.310387 | 0/5 | 0.56% | 0.30449 | 0.31039 | 0.30172 | 0.30699 | 0.30357 |
| 27 | `cyclic/numeric/robust` | 0.305309 | 0.003528 | 0.301750–0.310475 | 0/5 | 0.53% | 0.30454 | 0.31047 | 0.30175 | 0.30707 | 0.30271 |
| 28 | `cyclic_trend/categorical/maxabs` | 0.304337 | 0.002868 | 0.301586–0.307676 | 0/5 | 0.52% | 0.30718 | 0.30159 | 0.30290 | 0.30768 | 0.30233 |
| 29 | `cyclic_trend/categorical/robust` | 0.302469 | 0.003243 | 0.299316–0.306457 | 0/5 | 0.35% | 0.30545 | 0.30068 | 0.29932 | 0.30646 | 0.30044 |
| 30 | `cyclic_trend/categorical/standard` | 0.302048 | 0.003329 | 0.298981–0.306534 | 0/5 | 0.29% | 0.30459 | 0.30056 | 0.29898 | 0.30653 | 0.29957 |
| 31 | `cyclic_trend/numeric/maxabs` | 0.300617 | 0.002138 | 0.297825–0.303526 | 0/5 | 0.24% | 0.30353 | 0.30140 | 0.29946 | 0.30087 | 0.29783 |
| 32 | `cyclic_trend/cyclic/maxabs` | 0.300564 | 0.002664 | 0.297449–0.304681 | 0/5 | 0.24% | 0.30087 | 0.30053 | 0.29745 | 0.30468 | 0.29929 |
| 33 | `cyclic_trend/cyclic/standard` | 0.299269 | 0.002608 | 0.297065–0.302435 | 0/5 | 0.12% | 0.30178 | 0.29758 | 0.29707 | 0.30243 | 0.29749 |
| 34 | `cyclic_trend/cyclic/robust` | 0.299181 | 0.002002 | 0.297120–0.302192 | 0/5 | 0.16% | 0.30011 | 0.29802 | 0.29712 | 0.30219 | 0.29847 |
| 35 | `cyclic_trend/numeric/robust` | 0.299152 | 0.002729 | 0.295435–0.302587 | 0/5 | 0.16% | 0.30031 | 0.29982 | 0.29761 | 0.30259 | 0.29544 |
| 36 | `cyclic_trend/numeric/standard` | 0.298729 | 0.003069 | 0.294422–0.302493 | 0/5 | 0.13% | 0.30063 | 0.29851 | 0.29759 | 0.30249 | 0.29442 |

### Interpretation of the complete grid

The three top aggregate rows all use categorical date and categorical clock; the choice among robust, MaxAbs, and standard scaling barely changes their mean ranking. The margin between first and second is much smaller than the leader's seed SD. The best numeric-date candidate ranks fourth; the best categorical-date/cyclic-clock candidate ranks sixth. Cyclic calendar plus ordinal trend has the lowest aggregate results in this grid, but that is evidence for this classifier/sample/fold protocol only—not a universal claim about those features.

Severe-delay recall is low across the entire grid: the highest mean in the aggregate table is 1.23%, and the aggregate leader is 1.16%. Thus the grid does not establish an acceptable delay-warning or severe-delay classifier.

## Conditional ablations

Each seed's `reference` row is that seed's own 36-grid winner, so these rows are matched to different selected recipes when the seed winner differs. The following table reports the aggregate of those per-seed conditional runs. Removing one group means dropping its raw source; it does not mean replacing the feature with an alternate encoding. `with_arrival` adds scheduled arrival using the selected clock encoding. `without_scaling` was attempted but is excluded from numeric ranking because it failed.

| Ablation | Mean macro-F1 | Seed SD | Range | Mean severe recall | Seed 42 | Seed 43 | Seed 44 | Seed 45 | Seed 46 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `with_arrival` | 0.322995 | 0.006556 | 0.314398–0.329975 | 1.56% | 0.32727 | 0.31796 | 0.32537 | 0.32998 | 0.31440 |
| `reference` | 0.318983 | 0.005562 | 0.313035–0.327189 | 1.16% | 0.32159 | 0.31765 | 0.31545 | 0.32719 | 0.31304 |
| `without_duration` | 0.318668 | 0.005096 | 0.314109–0.326984 | 1.18% | 0.31968 | 0.31714 | 0.31542 | 0.32698 | 0.31411 |
| `without_distance` | 0.318149 | 0.004973 | 0.313582–0.325852 | 1.18% | 0.31990 | 0.31707 | 0.31434 | 0.32585 | 0.31358 |
| `without_carrier` | 0.312774 | 0.005084 | 0.307880–0.318937 | 0.87% | 0.31749 | 0.31056 | 0.30788 | 0.31894 | 0.30900 |
| `without_origin` | 0.310196 | 0.005118 | 0.304734–0.315848 | 0.76% | 0.31585 | 0.30619 | 0.30896 | 0.31524 | 0.30473 |
| `without_destination` | 0.308274 | 0.008236 | 0.298553–0.318787 | 0.43% | 0.31421 | 0.30696 | 0.30286 | 0.31879 | 0.29855 |
| `without_calendar` | 0.307136 | 0.003559 | 0.302742–0.311955 | 0.78% | 0.31195 | 0.30468 | 0.30800 | 0.30830 | 0.30274 |
| `without_departure` | 0.304839 | 0.005945 | 0.295709–0.310840 | 0.52% | 0.30941 | 0.30394 | 0.30430 | 0.31084 | 0.29571 |
| `without_scaling` | — | — | — | — | failed | failed | failed | failed | failed |

Scheduled arrival's seed-level macro-F1 changes relative to each matched reference were:

| Seed | Reference | With arrival | Paired seed gain | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 42 | 0.321590 | 0.327272 | +0.005682 | +0.008689 | +0.003917 | +0.003378 | +0.009647 | +0.002782 |
| 43 | 0.317650 | 0.317959 | +0.000309 | +0.000498 | +0.001501 | +0.000146 | −0.000668 | +0.000068 |
| 44 | 0.315451 | 0.325368 | +0.009916 | +0.010139 | +0.006525 | +0.013628 | +0.017479 | +0.001811 |
| 45 | 0.327189 | 0.329975 | +0.002786 | −0.003787 | −0.002915 | +0.009163 | +0.003528 | +0.007943 |
| 46 | 0.313035 | 0.314398 | +0.001363 | +0.007731 | −0.006223 | +0.000711 | −0.000565 | +0.005161 |

The average paired seed gain is **+0.004011** (seed-level sample SD **0.003869**); 20 of the 25 paired fold deltas are positive. Because each arrival ablation inherits the selected encoding/scaler of its own seed, this does not evaluate one fixed arrival-inclusive recipe. Ablations are conditional predictive comparisons, not causal effects, and isolated removal results do not authorize combining removals.

## Reproducibility and evidence files

The executions used the existing `.laia-venv` Python 3.10.22 environment, `nbclient` 0.10.2, and `nbformat` 5.10.4 to run temporary notebook copies with the prespecified sample limit and seeds. Reported run durations were:

| Seed | Notebook run duration |
|---:|---:|
| 42 | 1,126 s |
| 43 | 1,129 s |
| 44 | 957 s |
| 45 | 872 s |
| 46 | 562 s |
| Total | 4,646 s (about 77 min) |

The live source notebook was left output-free; no source notebook, feature configuration, Delivery workflow, or active feature profile was changed for the study. No application tests were rerun as part of these five executions.

Ignored local evidence includes full per-fold metric records, class supports, confusion matrices, input/config/source hashes, candidate timings, diagnostics, plots, and CSVs. The repository's `.gitignore` excludes `artifacts/`, so the links below resolve only in a checkout that retains these local artifacts; the report itself contains the complete 36-candidate macro-F1 ranking and ablation summaries.

- Per-seed evidence JSON: [`seed 42`](../../artifacts/feature-experiments-20261107-n10000-s42/feature-study-evidence.json), [`seed 43`](../../artifacts/feature-experiments-20261107-n10000-s43/feature-study-evidence.json), [`seed 44`](../../artifacts/feature-experiments-20261107-n10000-s44/feature-study-evidence.json), [`seed 45`](../../artifacts/feature-experiments-20261107-n10000-s45/feature-study-evidence.json), [`seed 46`](../../artifacts/feature-experiments-20261107-n10000-s46/feature-study-evidence.json).
- Aggregate JSON: [`multiseed-analysis.json`](../../artifacts/feature-experiments-20261107-n10000-seeds42-46/multiseed-analysis.json).
- Aggregate CSVs: [`encoding-multiseed-ranking.csv`](../../artifacts/feature-experiments-20261107-n10000-seeds42-46/encoding-multiseed-ranking.csv) and [`ablation-multiseed-ranking.csv`](../../artifacts/feature-experiments-20261107-n10000-seeds42-46/ablation-multiseed-ranking.csv).
- Each seed directory additionally contains `encoding-scaling-cv.csv`, `encoding-fold-scores.csv`, `feature-group-ablations.csv`, training-association and univariate-AUC tables, Spearman correlation tables, and plots.

SHA-256 checksums reverified on 2026-11-07:

| Evidence file | SHA-256 |
|---|---|
| Seed 42 evidence JSON | `6eab53df8c9b1b66832eb9bc4b041c433a434900dea983d687ba6925cd321f2a` |
| Seed 43 evidence JSON | `cf41a3abe92ed47c678c1ef1b0868f504d3e8b88332bfb5828385dc1ea1d8a86` |
| Seed 44 evidence JSON | `fa330f9c6b46653d440cd051373d200aff833650fa090c27039573900a569bab` |
| Seed 45 evidence JSON | `7da428860cc4354f1c140ebbe93f68cdc268c7c6f5ca3d0f3626e9b9e381b2f5` |
| Seed 46 evidence JSON | `0bbd8a8e6f315929d2e6b1d23a328af9cf4083145e6473a8c568afe73bd536f4` |
| Aggregate JSON | `e7e5e524118a40bfd4c97b95b7534e7f210a0242f7b50667813c68a280c8a3fc` |
| Aggregate encoding ranking CSV | `d29986e5c5c103c41298e908913b98e5519bfa0a2c09d49586e2eec336088d12` |
| Aggregate ablation ranking CSV | `e44e0cf0681c7dbf96b80a7ad326416ac50dbd2f3f45e06265495c7462087ea8` |

The concise chronological protocol and prior smaller exploratory run are in the [baseline feature-study record](7_BASELINE_FEATURE_STUDY.md). The earlier protected-period evaluation is reported separately in [L03 holdout results](6_L03_HOLDOUT_TEST_RESULTS_2026-11-07.md); do not merge its scores with this development-fold study.

## Limitations and next steps

1. **No stable winner:** the aggregate top-two gap (0.000079) is negligible against between-seed variation. The five sampling runs are repeated draws from the same source population with the same chronological protocol, not independent datasets or external replications.
2. **No confidence intervals:** seed SD is a descriptive stability measure. It is not a confidence interval, and resampling rows does not address dependence among flights on the same date.
3. **Weak severe-delay detection:** severe recall is roughly 0.1–1.2% for the date/clock/scaler grid. Do not infer this model is ready for warnings from macro-F1 or accuracy alone.
4. **Conditional arrival evidence:** arrival is promising but the gains are not positive on every matched fold and do not correspond to one fixed selected recipe.
5. **No final-test evidence here:** Q4 was not read during this study, and Jan–Sep 2023 was not used to select the candidates. The previous Q4 evaluation is already opened and must remain excluded from further feature selection.
6. **Earlier smaller run is not a tie-breaker:** the prior 2,000-row run selected `numeric/cyclic/maxabs` at mean macro-F1 0.34856, while this repeat's aggregate leader is different. The score levels are not a fair head-to-head estimate because the sampled rows differ; the change in leader reinforces sample sensitivity.
7. **No production migration:** the report does not change `configs/flight_features.json`, model thresholds, the Delivery candidate policy, or any serving artifact.

Recommended follow-up, subject to a new prespecified decision: keep `categorical/categorical/robust` and arrival inclusion as candidates rather than defaults; evaluate a fixed recipe on a larger or fully specified development population with date-aware uncertainty; and make the delayed-flight and severe-delay precision/recall trade-offs explicit before any model-selection or warning-threshold policy is frozen. Keep the final protected period out of this process.
