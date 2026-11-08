# Frozen validation leader — full held-out test results

Requester: **jnmonsanto**. Evaluation run: 2026-11-07. This is a one-time evaluation of the previously selected validation leader on the reserved October–December 2023 period. It was not used for feature/model selection or retuning.

## Result

The frozen candidate **`textual/all/logistic`** scored **0.3489 macro-F1** across all 1,725,357 eligible common-input flights in the Q4 2023 holdout. Its original validation score was 0.3774 macro-F1, measured on a separate 2,000-flight validation sample. Test performance is weaker, particularly for delayed flights.

| Metric | Validation sample (Jan–Sep 2023) | Full held-out test (Oct–Dec 2023) |
|---|---:|---:|
| Evaluated rows | 2,000 | 1,725,357 |
| Accuracy | 0.7260 | 0.7900 |
| Macro-F1 | **0.3774** | **0.3489** |
| Macro one-vs-rest ROC-AUC | 0.5989 | 0.5602 |
| Severe-delay average precision | 0.1120 | 0.0511 |
| Severe-delay recall | 0.0745 (12/161) | 0.0488 (3,471/71,145) |

The higher test accuracy is not evidence of a better model: on-time flights make up most of the test population, and accuracy is dominated by this majority class.

### Test classification metrics

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| `on_time` | 0.8555 | 0.9164 | 0.8849 | 1,466,871 |
| `moderate_delay` | 0.1503 | 0.0815 | 0.1057 | 187,341 |
| `severe_delay` | 0.0663 | 0.0488 | 0.0562 | 71,145 |
| **Macro average** | **0.3574** | **0.3489** | **0.3489** | **1,725,357** |
| Weighted average | 0.7464 | 0.7900 | 0.7661 | 1,725,357 |

Confusion matrix (rows = actual classes, columns = predicted classes; order: `on_time`, `moderate_delay`, `severe_delay`):

```text
[[1344313, 80621, 41937],
 [ 165141, 15266,  6934],
 [  61984,  5690,  3471]]
```

Additional probability metrics: log loss **0.6254**; macro OvR ROC-AUC **0.5602**; severe-delay average precision **0.0511**.

## Frozen model and feature set

The validation search's highest macro-F1 was tied between `textual/all/logistic` and `textual/pca_2/logistic` (both 0.3774). Before inspecting test outcomes, this run used the notebook's lexically ordered provisional leader, **`textual/all/logistic`**. The tied PCA candidate was not separately evaluated on test.

The model was refitted using the same 2,000-row 2022 training reservoir protocol as the original comparison, then scored once across the full eligible Q4 holdout population. It used the shared `fit_experiment` implementation: all extracted textual-profile features, a fitted categorical vocabulary/feature representation, and multinomial logistic regression (`max_iter=1500`, `random_state=42`).

| Input / derived feature | Representation |
|---|---|
| Operating/reporting carrier (`OP_UNIQUE_CARRIER`) | Categorical |
| Origin (`ORIGIN`) | Categorical |
| Destination (`DEST`) | Categorical |
| Flight year from `FL_DATE` | Categorical |
| Month name from `FL_DATE` | Categorical |
| Day of month from `FL_DATE` | Categorical |
| Weekday name from `FL_DATE` | Categorical |
| Scheduled departure hour from `CRS_DEP_TIME` | Categorical |
| Scheduled departure minute from `CRS_DEP_TIME` | Categorical |
| Scheduled duration (`CRS_ELAPSED_TIME`) | Numeric |
| Distance (`DISTANCE`) | Numeric |

Thus date and departure clock values are represented as categories, **not sine/cosine**. Scheduled arrival time is not a model feature in this winning profile. It was nevertheless required, along with the other candidate raw inputs, when defining the common complete-input population used for the cross-profile experiment.

Only approved information available before scheduled departure was used. Labels were created from `ARR_DELAY`; cancelled, diverted, and invalid-target rows were excluded.

## Split, sampling and data provenance

- Train period: 2022-01-01 through 2022-12-31. The 2022 eligible common-input population contained **6,532,003** flights; the seeded reservoir selected **2,000** (seed **42**), with support 1,552 on-time, 286 moderate-delay, 162 severe-delay.
- Validation period: January–September 2023. The previously saved comparison used a separate 2,000-flight sample; its support was 1,550 / 289 / 161.
- Test period: 2023-10-01 through 2023-12-31. It contained **1,725,357** eligible common-input flights among **1,733,139** raw rows (5,269 cancelled; 2,513 diverted). Every eligible Q4 row was scored; class support was 1,466,871 / 187,341 / 71,145.
- The earlier run scored a seeded 2,000-row reservoir sample (seed **44**) from this same frozen candidate and is retained only as a preliminary diagnostic in the interaction history. It is not the reported full-Q4 result. No uncertainty intervals or subgroup reliability analyses were computed.
- Test archive SHA-256 values were checked against `docs/feature-engineering/BTS_SOURCE_MANIFEST.json`:

| Partition | SHA-256 |
|---|---|
| 2023-10 | `a92cc51c6bb1e7fcf2732e27ac36ebbc92293acf8e3c0b33126abe28698ecf51` |
| 2023-11 | `9ad54595568704a1cb7d821908611c220cf36da4d9a5ccea03b4deb9053b5025` |
| 2023-12 | `c8391a3f06749b6ee4dec493fb7974f398b9d066a4e731c4cbb8932eddb774ce` |

The original 72-run validation evidence, including training/validation archive hashes and the selected candidate, is [experiment-evidence.json](../../artifacts/feature-experiments-20261025-185457-850607/experiment-evidence.json). The model was freshly fitted for this holdout run and was not serialized or promoted.

Runtime: Python **3.10.22**, NumPy **2.2.6**, scikit-learn **1.7.2**. The configured feature file is [flight_features.json](../../configs/flight_features.json), SHA-256 `a40c62fa7c317e46ebe723e94da69b805b15002be3fa68ff1132eacfd364dfc0`. This local run used repository HEAD `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3`; the worktree already contained unrelated memory-record changes. No application source was changed.

## Interpretation and limitations

The full-test macro-F1 fell by about **0.0285**, macro OvR AUC by **0.0388**, and severe-delay AP by **0.0609** versus the validation sample. Severe recall fell from 7.45% to 4.88%. The full test's severe-delay prevalence was 4.12%, versus 8.05% in validation, so temporal class-prevalence shift is evident. At its default decision rule, the classifier misses 67,674 of 71,145 severe-delay flights and 172,075 of 187,341 moderate-delay flights.

This is a weak delayed-flight classifier despite respectable accuracy. Do not select or tune another model against these test outcomes. If model development resumes, keep these results as the frozen holdout evidence and use development/training data for further changes; a new independent test period would be needed for another unbiased final estimate.

The full scan, model fit and scoring took **998.89 seconds** total (fit: **0.22 seconds**). The 2,000-row train reservoir was unchanged from the original protocol; expanding the test side to the full population did not alter candidate selection or tune the model.
