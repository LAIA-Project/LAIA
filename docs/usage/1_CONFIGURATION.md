# Model and feature configuration

Created 8 November 2026. One JSON describes an **evaluation procedure matrix**;
the fitted winner exports a different JSON describing its **actual inference
contract**. Do not confuse the two.

## Two configuration layers

| File | Owns | When applied |
| --- | --- | --- |
| [configs/flight_features.json](../../configs/flight_features.json) | Classes, raw fields/aliases, availability, validation, request limits, feature profiles | Extraction and API validation; training starts from this contract |
| [configs/flight_features.schema.json](../../configs/flight_features.schema.json) | Runtime-contract structure | Validation/tests |
| [configs/training/schema.json](../../configs/training/schema.json) | Model/feature/representation/search/seed/resource schema | Configuration admission |
| [configs/training/](../../configs/training/) named JSON | Which complete procedures to evaluate and how | Shared training engine/Delivery |
| Generated `selected/feature_config.json` | Exact recipe and fitted model settings used by selected predictor | Serving and artifact/registry verification |

The source runtime default is `categorical_robust` with logistic regression.
This is a local baseline/reference, **not a restriction on configurable Delivery**.
Changing `active_profile` in a file cannot convert an already fitted artifact.
The service checks the supplied config fingerprint against the predictor's saved
config and rejects mismatches.

## Supplied examples

| File | Intended use | Current maximum fits |
| --- | --- | ---: |
| [baseline_delivery.json](../../configs/training/baseline_delivery.json) | Fixed logistic; 3 date × 3 clock encodings × 5 projections (45), robust scaler, no grid search, three seeds, no notebook export, winner export | 676 |
| [delivery.json](../../configs/training/delivery.json) | Logistic C grid, all date/clock/scaler options and projections, fixed plus selector recipes with the notebook export, five seeds, winner export | 498,073 |
| [unified_training.json](../../configs/training/unified_training.json) | Four models with nested grids, pooled development; no export | 925 |
| [logistic_feature_grid.json](../../configs/training/logistic_feature_grid.json) | 36 date/clock/scaler procedures, no projection/export | 900 |
| [all_models.json](../../configs/training/all_models.json) | 14 models x 5 representation choices, fixed parameters, export | 1,751 |

Copy an example to a reviewed new basename under `configs/training/`; do not edit
runtime JSON for each experiment. Model names must be unique; to compare two
settings of one family use its grid or separate files. "All" is not a special
model name: list the 14 names explicitly. Research examples are not automatically
Delivery-ready: explicit export/selection/max_fits admission is still required.

The requested [baseline release guide](6_BASELINE_DELIVERY.md) explains how to
select `delivery.json` through the existing trusted develop-push chain
and exact MLflow/Staging identity checks. It reports delayed-warning precision
but imposes no floor; macro-F1 ranks complete procedures.

## Every top-level key

| Key | Meaning |
| --- | --- |
| `version` | Schema version 1 |
| `models` | Nonempty selected classifier list; each has `name`, `parameters`, optional `search` |
| `features` | Lists of date/clock/scaler alternatives and one whole-source drop set |
| `representations` | Nonempty `none`/`pca`/`lda` alternatives, projection scope/components |
| `validation` | Period, five chronological outer folds, sampling seeds, classifier/final seeds, sample cap and inner folds |
| `feature_selection` | Required. `enabled` (boolean) declares whether the run must use the notebook export; `policy_path` (required when enabled, forbidden when disabled) pins the exact versioned artifact |
| `selection` | Macro-F1 ranking, explicit optional quality minima and optional Q4 finalist comparison (required for Delivery) |
| `resources` | Dense-array, procedure/fit, optional association-test, and optional between-fit time budgets |
| `export_models` | Whether to final-search/refit/export one aggregate winner |

Unknown structural keys are rejected. JSON schema is followed by semantic and
estimator-parameter checks; some parameter/data compatibility is only knowable
at fit time. No arbitrary Python estimator objects are instantiated from JSON.

## Raw features and encodings

Cleared sources: `FL_DATE`, `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST`, `CRS_DEP_TIME`,
`CRS_ARR_TIME`, `CRS_ELAPSED_TIME`, `DISTANCE`. All are included in generated
recipes unless excluded through `drop_sources`.

| Setting | Allowed choices and exact meaning |
| --- | --- |
| `date_encodings` | `numeric`: month/day-of-month/day-of-week numbers; `categorical`: those parts one-hot; `cyclic`: paired sin/cos parts; `cyclic_trend`: cycles plus ordinal days since 2022-01-01 |
| `clock_encodings` | `numeric`: hour/minute numbers; `categorical`: hour/minute one-hot; `cyclic`: minute-of-day sin/cos with period 1,440 |
| `numeric_scalers` | `standard`, `robust`, `maxabs`, `none`; unscaled one-hot indicators before projection |
| `drop_sources` | One list removing every derived feature for those raw sources; compare separate files for different drop sets |

Scheduled arrival uses the same clock encoding as departure. To exclude it,
set `"drop_sources": ["CRS_ARR_TIME"]`; to retain all sources, use `[]`.
The former `include_arrival` key is no longer accepted; migrate `[false]` by
adding `CRS_ARR_TIME` to the drop list, and `[true]` by leaving it out.
For former `[false, true]` comparisons, use separate files with those two drop
sets. All shipped training configurations now retain every legal source by default.
For a deliberate ablation, list only the sources you intend to exclude.

Carrier/airports stay nominal one-hot categories. Raw HHMM is parsed, not used as
an artificial continuous distance. Departure is origin-local and arrival
destination-local; subtracting them does not give duration. Use published
`CRS_ELAPSED_TIME`. No timezone/DST/rollover data exists for valid UTC epoch
conversion. Configurable recipes omit year; `cyclic_trend` supplies a distinct,
explicit ordinal trend. Day-of-month cycles use the actual month's length.

The default categorical/robust recipe has 12 logical features: carrier, origin,
destination, duration, distance, month, day-of-month, day-of-week, departure-hour,
departure-minute, arrival-hour and arrival-minute. Ten are categorical; only
duration/distance receive robust scaling. Encoded column counts depend on the
training-fold vocabulary. Scheduled arrival is known before departure; actual
arrival, tail assignment and delay causes are not cleared predictors.

The common sampling population currently requires valid scheduled arrival even
for procedures that omit it. This is a documented population constraint, not
evidence that missing-arrival rows are representative or usable in every API.

## PCA/LDA representations

Examples:

```json
"representations": [
  {"kind": "none", "scope": "numeric"},
  {"kind": "pca", "scope": "numeric", "components": 0.95},
  {"kind": "pca", "scope": "all", "components": 2},
  {"kind": "lda", "scope": "all", "components": 2}
]
```

- `numeric`: project numeric coordinates, retaining separate one-hot columns.
  Frozen categorical/robust numeric projection sees only duration/distance.
- `all`: project the full encoded matrix, including one-hot columns; often much
  more expensive because of densification.
- PCA uses an integer component count or variance fraction strictly between 0/1.
- LDA uses one/two components (three classes imply maximum 2), subject to feature/
  class rank. It is supervised and fits on training labels only.
- `none` has no projection. Do not use irrelevant component settings.

All scaling/vocabulary/projection fitting is repeated inside the appropriate
training partition, including inner grid folds.

## Supported models

| JSON name | Meaning |
| --- | --- |
| `logistic` | Logistic regression |
| `mdc` | Euclidean nearest class centroid, equal class treatment |
| `mahalanobis` | Centroids with pooled within-class Ledoit-Wolf covariance, not QDA |
| `lda` | Gaussian linear discriminant classifier |
| `fisher_lda` | Equal-prior LDA projection then Euclidean centroid classifier |
| `gaussian_nb` | Gaussian Naive Bayes |
| `qda` | Class-specific Gaussian covariance/quadratic discriminants |
| `knn` | K-nearest neighbors |
| `svm` | SVC, default RBF without probability estimation |
| `tree` | Decision tree |
| `forest` | Random forest |
| `adaboost` | AdaBoost |
| `xgboost` | CPU histogram XGBoost |
| `lightgbm` | CPU LightGBM |

LDA preprocessing is separate from either LDA classifier convention. MDC,
Mahalanobis, Fisher and default SVM do not expose probabilities; the evaluation
report explicitly marks unsupported probability metrics. No fake probabilities
are derived from distances. Historical pre-Stage 2 `fisher_lda` meant Gaussian LDA:
use `lda` for that meaning in new files.

## Fixed parameters and grids

```json
"models": [
  {
    "name": "logistic",
    "parameters": {"max_iter": 1500},
    "search": {"enabled": true, "param_grid": {"C": [0.1, 1.0, 10.0]}}
  },
  {
    "name": "tree",
    "parameters": {"max_depth": 6},
    "search": {"enabled": false, "param_grid": {}}
  }
]
```

Fixed parameters merge with registry defaults. Grid values override them only
within each independent inner-fold trial. Multiple parameter lists form a
Cartesian product. Disabled search requires an empty grid; enabled empty grid
is one fixed-setting inner trial. Do not put `random_state` in a search grid:
use the validation seed controls. All families use the same declarations, but
valid hyperparameters differ by estimator.

## Seeds, quality and resources

```json
"validation": {
  "period": "pooled_development",
  "folds": 5,
  "inner_folds": 3,
  "seed_count": 5,
  "base_seed": 42,
  "classifier_seed": 42,
  "final_refit_seed": 42,
  "max_per_split": 10000
},
"selection": {"metric": "macro_f1", "minimum": {}, "q4_comparison": {"seed": 42}},
"resources": {
  "max_dense_bytes": 268435456,
  "max_runs": 100,
  "max_fits": 1000
},
"export_models": true
```

Use `seeds:[42,43,44,45,46]` **or** `seed_count`+`base_seed`, never both.
10/20 seeds are supported but require larger measured budgets. Sampling seeds
vary reservoirs, not date shuffling. `classifier_seed` stays fixed during
validation and final inner search; `final_refit_seed` controls final sampling and
each refitted family finalist. No best seed or implicit ensemble is selected.

### Q4 best-of-family comparison

Delivery requires `selection.q4_comparison` and `validation.period:
"pooled_development"` with exports enabled. Development folds choose each
family's best complete recipe; a fresh development-only grid/refit freezes
those champions. The same Q4 population then selects the final winner by
macro-F1, delay precision/severe recall/name tie-breakers and configured minima.

`"q4_comparison":{"seed":42}` evaluates full eligible October–December2023 data.
Add `"max_rows":10000` for a bounded shared reservoir sample. Omission means
full data; null/zero/negative caps are rejected. The sample is shared, never
resampled per finalist; all Q4 eligibility/invalid-input counts are saved.
These are Q4 selection results, not an independent final test.

Without `q4_comparison`, research retains development-only selection of one
global aggregate winner. Such a configuration is not Delivery-admissible.
Q4 mode reserves one final fit per model plus each family's maximum grid search
size times `inner_folds`; Q4 inference is not a fit but consumes time and storage.

`2022_only` or `pooled_development` (January 2022-September 2023) are supported.
Five outer folds are required. Sample cap is per historical train/validation
split; it does not bound raw archive scan time.

Optional minima: `delay_precision`, `delay_recall`, `severe_precision`,
`severe_recall`, each 0-1. Explicit `{}` means **no quality floor**, as requested:
the best complete candidate may win below 80% delay-warning precision.
Configured minima apply to equal-fold/equal-seed aggregates and Q4 finalists;
equality passes.
Delivery rejects missing explicit `selection`/`minimum`; research normalizes an
omitted selection to macro-F1/no floors. Neither is a production-quality claim.

`max_runs` bounds seed/procedure pairs, including each selector counterpart.
`max_fits` bounds outer/inner/final-search/refit attempts and is mandatory for
search and Delivery. When `feature_selection` is enabled,
`resources.max_feature_selection_tests` is required and bounds raw-coordinate
association tests, including their block repetitions and nested/refit searches.
Dry-run reports both expanded fit and association-test upper bounds; neither cap
is automatically increased. `max_dense_bytes`
guards specific dense arrays/workspaces, **not total RSS**. Optional
`estimated_seconds_per_fit` supplies a planning estimate; `max_seconds` checks
between fits and Q4 scan/inference batches and cannot interrupt native code. CPU GPU-device overrides are
rejected for supported boosting runtime.

Every training configuration must declare `feature_selection.enabled`; omitting the
block fails validation. All shipped configurations set `enabled: true` and pin the
notebook export. Set `enabled: false` (without `policy_path`) to run fixed recipes
only. The notebook exports `feature-selection-policy.json`
with its descriptive evidence; copy the reviewed artifact under
`configs/training/policies/` and pin its exact path. The project baseline already
does this for the notebook export from 2026-11-08 at 23:04; it does not require
creating another experiment configuration. For other opt-in experiments:

```json
"feature_selection": {
  "enabled": true,
  "policy_path": "configs/training/policies/feature-selection-policy.json"
},
"resources": {
  "max_fits": 2000,
  "max_feature_selection_tests": 100000
}
```

This is an excerpt to merge into a complete training configuration. Admission
accepts policy filenames directly under `configs/training/` or its `policies/`
subdirectory; the subdirectory keeps policy artifacts separate from experiment
JSON files during CI schema validation.
It fails for a missing/invalid artifact, class/source incompatibility, an artifact
exported for a different feature contract (`configs/flight_features.json` changed
since the notebook ran; rerun the notebook and re-pin), or any
`drop_sources` exclusion; the selector never resurrects an excluded source.
With `enabled: false` the fixed procedures and fit behavior are unchanged.
For Delivery, explicitly pass the same path with
`--feature-selection-policy` and configure repository variable
`LAIA_FEATURE_SELECTION_POLICY` to match it exactly. See
[feature and training usage](2_FEATURES_AND_TRAINING.md#optional-fold-local-source-selection).

Dry-run every changed file:

```bash
python -m check_jsonschema --schemafile configs/training/schema.json \
  configs/training/baseline_delivery.json
python -m scripts.training.delivery \
  --training-config configs/training/baseline_delivery.json --dry-run
```

See [training](2_FEATURES_AND_TRAINING.md) for fitting/ranking/export and
[operations](5_OPERATIONS.md) for exact MLflow/Delivery/Staging admission.
