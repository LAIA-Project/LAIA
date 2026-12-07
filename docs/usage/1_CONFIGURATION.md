# Model and feature configuration

> Current local training: [compact encoding/imbalance search](../model-development/COMPACT_SEARCH.md), with 975 CPU fits and five final seeds. Earlier baseline/staged examples below retain their historical or release-specific scope; local exports do not automatically replace reviewed release configuration.

> Next opt-in study: [temporal-large.json](../../configs/training/temporal-large.json)
> uses the compact protocol with four expanding windows, three encoding-diverse
> finalists per family and 50k/100k/200k learning curves. It screens all three
> policies; its CPU bound is 2,061 fits and 45 final validation evaluations.
> Export size is fixed at 200k before evaluation. See
> [the new study step](../model-development/TEMPORAL_LARGE_SEARCH.md).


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

New 6 December experiment: [ablations/exhaustive.json](../../configs/training/ablations/exhaustive.json)
uses `validation.search_protocol: "joint"`, forest/XGBoost/LightGBM, all 591,871
compatible derived-feature subsets, five projection alternatives, four parameter
combinations per family and five seeds. Its base bound is 887,806,515 classifier
fits. Retained caps intentionally reject it before expansion. See the
[derived-feature/joint-search guide](../model-development/DERIVED_FEATURE_ABLATIONS.md).
The table below describes legacy examples; their default protocol stays nested.

| File | Intended use | Current maximum fits |
| --- | --- | ---: |
| [compact.json](../../configs/training/compact.json) | Completed two-window, three-policy study; notebook default | 975 |
| [temporal-large.json](../../configs/training/temporal-large.json) | Opt-in four-window study, encoding-diverse tuning, three training sizes; only 200k exported | 2,061 |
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
| `features` | Date/clock/scaler alternatives; legacy raw-source sets/drop set or exhaustive compatible derived-feature catalog |
| `representations` | Nonempty `none`/`pca`/`lda` alternatives, projection scope/components |
| `validation` | Period, `search_protocol`, five chronological folds, seeds and sample cap; inner folds apply only to nested search |
| `feature_selection` | Required. `enabled` (boolean) declares whether the run must use the notebook export; `policy_path` (required when enabled, forbidden when disabled) pins the exact versioned artifact |
| `selection` | Macro-F1 ranking, explicit optional quality minima and optional Q4 finalist comparison (required for Delivery) |
| `resources` | Dense-array, procedure/fit, optional association-test, and optional between-fit time budgets |
| `export_models` | Joint mode requires true and exports one fixed winner per family/seed; legacy research may final-search/refit one aggregate winner |
| `temporal_study` | Opt-in compact extension: learning-curve sizes/seeds, prespecified export size and shared validation sample size; see the temporal-large guide for invariants |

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
| `xgboost` | CPU-portable histogram XGBoost; optional GPU training via execution policy |
| `lightgbm` | CPU-portable LightGBM; optional GPU training via execution policy |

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
within each independent inner-fold trial under the legacy nested protocol.
Under `joint`, each grid combination is a separate fixed candidate evaluated on
the five chronological 2022 folds and all seeds. There is no inner or final
parameter search. Multiple parameter lists form a Cartesian product. Disabled
search requires an empty grid; an enabled empty grid has one combination.
Do not put `random_state` in a search grid:
use the validation seed controls. All families use the same declarations, but
valid hyperparameters differ by estimator.

## Seeds, quality and resources

`validation.search_protocol` accepts `compact`, `staged`, `joint` or `nested` (the omitted
legacy default). Staged mode uses its explicit policy/catalog and five final
seeds; see the implemented staged-search guide. Joint mode requires `period: "2022_only"`, at least five distinct seeds,
`export_models: true`, disabled ranked-source selection and no local Q4
comparison. `inner_folds` has no effect in joint mode. One complete candidate
including fixed parameters is chosen per family by 2022 CV; that same candidate
is fitted for each original seed and evaluated on January–September 2023.
CV scores are selection evidence; repeated tuning against 2023 invalidates its
role as a separate evaluation. The following pooled-development/Q4 example is
legacy standalone configuration, not the joint notebook protocol.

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

Without `q4_comparison`, legacy nested research retains development-only selection of one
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
`resources.cache` optionally enables run-scoped LRU caching. Enabled caches
require positive `max_bytes` (stored serialized payload bytes) and `max_entries`.
The exhaustive example uses 128 MiB/256 entries. Reuse binds exact training
inputs/labels/seed/transform/code identities; validation is transform-only.
Omission or `{"enabled": false}` disables it. It does not change classifier fit
counts, resume results or load disk caches. Successful runs write `cache.json`.
Joint procedures include each fixed grid combination: for S seeds, O folds and
C complete subset/projection/model/parameter candidates, fits are S*O*C plus
S*number_of_families final fits. Joint counts have no inner/final-search term.
`max_fits` bounds outer/inner/final-search/refit attempts and is mandatory for
search and Delivery. When `feature_selection` is enabled,
`resources.max_feature_selection_tests` is required and bounds raw-coordinate
association tests, including their block repetitions and nested/refit searches.
Dry-run reports both expanded fit and association-test upper bounds; neither cap
is automatically increased. `max_dense_bytes`
guards specific dense arrays/workspaces, **not total RSS**. Optional
`estimated_seconds_per_fit` supplies a planning estimate; `max_seconds` checks
between fits and Q4 scan/inference batches and cannot interrupt native code. Direct model GPU-device overrides are
rejected for supported boosting runtime.

Every training configuration must declare `feature_selection.enabled`; omitting the
block fails validation. The default release configurations retain `enabled: true`
and pin the notebook export; the opt-in exhaustive study disables ranking. Set `enabled: false` (without `policy_path`) to run fixed recipes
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

### Local joint-search continuation (6 December 2026)

`resources.checkpoint.enabled: true` enables verified fold/refit/validation
checkpoints. Repeat the local CLI command with `--resume`, identical data/config/
source/runtime and the same owned output directory. Notebook users set
`LAIA_NOTEBOOK_RESUME=1` and the original explicit `LAIA_NOTEBOOK_OUTPUT_DIR`.
An exclusive OS lock protects writes; incomplete/corrupt tasks are recomputed.
The preprocessing/PCA/LDA cache remains in memory and restarts empty. Full planned
workload caps still apply; bounded local execution is available. Checkpoints
are local operational evidence, not release dependencies or VM training input.
See [resumption protocol, counters and recovery limitations](../model-development/DERIVED_FEATURE_ABLATIONS.md#resuming-interrupted-joint-training).

### Bounded workers and optional GPUs (6 December 2026)

`resources.execution` enables spawned local joint-fold workers with parent-only
checkpoint writes and private caches. Explicit CPU/thread, parent/worker memory
reservations and detected affinity/cgroup capacity limit concurrency. Memory
admission is not a hard RSS/VRAM cap. `accelerator: "auto"` probes XGBoost/LightGBM,
serializes GPU fits and falls back to CPU when unavailable; forest and PCA/LDA
remain CPU. GPU builds/drivers are optional and separate from CPU serving.
Auto-mode budgets include a possible additional CPU attempt for each booster fit;
unchanged safety caps still block the full exhaustive workload. `execution.json`
records device/concurrency/cache evidence; resolved backend/thread identity must
match on resume. No GPU speedup or real hardware transfer has been verified.
See [resource, resumption and accelerator details](../model-development/DERIVED_FEATURE_ABLATIONS.md#bounded-parallel-execution-and-optional-gpus).

## Measured local performance — 6 December 2026

A four-season 2022 BTS benchmark used 10,000 eligible flights, the three declared
model families, all five projection arms and five chronological folds. Across
nine small cases, 330 fold fits completed without failed candidates. On the
i9-9900K machine with 64 GB RAM, eight workers with one thread took 15.02 seconds
(repeat: 14.77 seconds) for the 30-fold stress mix, versus 66.53 seconds with one
worker. Peak summed process-tree RSS was 2.13 GiB. Recommend 8×1 for dedicated
bounded studies or 4×1 for lighter work, retaining the portable 2×1 default.
No source/config settings were changed. GPU was not usable from this environment.

Uniform-subset calibration extrapolates 8.08 years at 8×1; the broad-feature
stress mix gives about 14 years. These are conditional scenarios, not confidence
bounds or a guarantee. The eager full catalog and verbose Gaussian/fold reports
also imply much more RAM/disk than this machine has. Keep full-study caps blocked;
stream candidate/aggregate state and compact diagnostics before a full run,
without excluding valid feature combinations. See [measurements, scope, machine
profile and caveats](../model-development/benchmarks/2026-12-06/REPORT.md).

## Bounded staged search implemented — 6 December 2026

Use `configs/training/ablations/staged.json` for the earlier forest/XGBoost/LightGBM
study. All 14 model families remain selectable via the baseline catalog. The new
protocol budgets 500 subset/projection pairs, 50 promotions, five survivors,
40 parameter trials, ten local alternatives and three confirmation recipes per
family, followed by five final seeds. CPU cap: 4,350 attempts; 2,442 seeded
candidate evaluations; 15 held-out inference evaluations. Search scores are
compact, the full catalog is never materialized, and `selection.json` is bound
into the frozen manifest. Current final sample cap is 10,000 eligible 2022 rows.
Validation labels are sampled only after selection; no Q4 fitting occurs. This
is a heuristic search, not exhaustive coverage. The legacy experiment and
default release bundle are preserved. See [protocol, source provenance, stopping
rules, resource budgets and release evidence](../model-development/STAGED_SEARCH.md).

## Validation-selected VM candidates — implemented 6 December 2026

The staged experiment uses `selection.seed_policy: "best_validation"`. Train and
validate all five classifier seeds on fixed populations, choose each family's
validation winner by macro-F1/delay precision/severe recall/lowest seed, and
retain every artifact and validation record locally. A version3 selected-only
bundle under `vm-candidates/<bundle-id>/` carries only the chosen three weights
plus all-seed audit metadata. The VM evaluates those exact candidates, deploys
the Q4 winner with its own selected seed/hash, and logs `q4_selected.*` and all
validation scores in MLflow. Existing version2 bundles retain legacy behavior.
Use the matching reviewed experiment/catalog when verifying/adopting a new
bundle; legacy release defaults are unchanged. Q4 is model-selection evidence
when it chooses promotion. See [bundle paths, verification, seed policy and
scientific limits](../model-development/VALIDATION_SEED_HANDOFF.md). No actual VM transfer/MLflow write occurred here.

## Current compact study — 6 December 2026

The notebook now defaults to `configs/training/compact.json` and `search_protocol: "compact"`. It keeps all predictor quantities, omits year/PCA/LDA from predictors and compares48 grouped encoding recipes ×three training imbalance policies on two fixed2022 chronological windows. The top2 encoding/policy pairs per family get eight regularization settings, followed by five final seed refits per selected family. CPU cap975fits(864screen+96grid+15final),495candidate/fidelity evaluations,15natural2023validation inference evaluations. Search fits up to10kactualtraining rows/window; final cap50k(49998ifexactthreeclassbalance). Allfive runs and per-class reports/counts are retained; only one validation-selected artifact per family goes into the verifiedthree-candidate VM bundle. A compact BTS experiment has now completed; no VM transfer has occurred (see completed results below).

Natural/weighted training shares rows; weights use only training labels. Balanced class reservoirs draw unique eligible flights within each training window; holdouts and2023 stay natural. PCA/LDA remain exploratory training-only notebook diagnostics. Cache/resume/source-identity/parent-only journal and bounded CPU/GPU retry controls remain active; autoGPU mode needs an explicit1625fit allowance. Historical baseline/exhaustive/staged sections below or above retain their original scope; they are not current notebook defaults. [Current protocol, precise windows/grids and limitations](../model-development/COMPACT_SEARCH.md).

## Completed compact run — 6 December 2026

The full local experiment completed: 975 classifier fits, 15 final validation evaluations, 27min46s journal elapsed; 15 local model artifacts and three selected-only VM candidates verified. Five-seed mean macro-F1 changed RF0.339887→0.370414 / XGB0.336346→0.379397 / LGB0.337046→0.374122. Mean severe recall changed 4.03%→49.22% / 3.58%→40.66% / 3.71%→39.07%, respectively. Selected seeds are RF43/ XGB42/ LGB42. The same natural 10k 2023 validation sampling provenance/support is verified; multiple training interventions changed together, so this is not isolated causal evidence. Severe precision remains ~12%, with many false alerts and lower overall accuracy. No new in-sample training evaluation or calibrated operating point was established. [Measured results, per-seed scores, hashes, runtime scope and limitations](../model-development/experiments/2026-12-06-compact/REPORT.md). No VM transfer, Q4 evaluation or MLflow publication was performed. Earlier pending-run statements record implementation/proposal time and are superseded by this observed completion.
