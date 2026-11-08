# LAIA - Group 6

End-to-end MLOps project for **flight arrival-delay severity**, Advanced
Artificial Intelligence Laboratory 2026-2027.

Team: José Nuno Monsanto, André Silva, Bruno Su Du and Miguel Santos.

## Contents

- [Project baseline](#project-baseline)
- [Current state and evidence](#current-state-and-evidence)
- [Architecture and file ownership](#architecture-and-file-ownership)
- [Local setup](#local-setup)
- [Data, labels and legal predictors](#data-labels-and-legal-predictors)
- [Feature-only notebook](#feature-only-notebook)
- [Configurations: models, features, projections, grids and seeds](#configurations-models-features-projections-grids-and-seeds)
- [Training, ranking and one final model](#training-ranking-and-one-final-model)
- [Serving and the batch API](#serving-and-the-batch-api)
- [MLflow and release workflows](#mlflow-and-release-workflows)
- [Monitoring](#monitoring)
- [Validation and troubleshooting](#validation-and-troubleshooting)
- [Documentation organization](#documentation-organization)
- [AI-assisted development and shared context](#ai-assisted-development-and-shared-context)

## Project baseline

Our project's baseline is the **logistic-regression comparison configuration**
in [baseline_delivery.json](configs/training/baseline_delivery.json). It defines
the starting experiment for model development and Delivery, rather than assuming
that one encoding or projection is already the best.

| Setting | Current baseline |
| --- | --- |
| Classifier | Logistic regression only; `max_iter: 1500` |
| Hyperparameter search | Nested grid over `C: [0.1, 1.0, 10.0]` |
| Selected predictors | Airline, origin, destination, scheduled duration, distance, flight date, scheduled departure and scheduled arrival; `drop_sources: []` retains all eight groups |
| Date encodings | Numerical, categorical, cyclical, and cyclical plus ordinal-day trend |
| Clock encodings | Numerical, categorical and cyclical; the same choice applies to departure and arrival |
| Numeric scaling | Standard, robust, max-absolute and none |
| Feature representations | No projection; PCA retaining 95% variance on numeric-only or all encoded inputs; LDA with up to two components on numeric-only or all encoded inputs |
| Development period | January 2022–September 2023; up to 10,000 retained flights per configured historical split |
| Validation | Five chronological outer folds and three inner folds for grid search |
| Sampling seeds | Five seeds: 42–46; classifier and final-refit seeds fixed at 42 |
| Ranking | Development macro-F1 selects one recipe per model family; Q4 macro-F1 selects the best finalist, with delay precision then severe recall as tie-breakers |
| Quality minima | `selection.minimum: {}` explicitly imposes no minimum precision or recall |
| Q4 comparison | Full eligible October–December 2023 dataset; `selection.q4_comparison: {"seed": 42}` omits `max_rows`, so no cap applies |
| Final export | Enabled: search/refit each family champion using development only, compare frozen finalists on Q4, then export/register the exact winning predictor/configuration without another fit |
| Workload limits | 240 procedures, 1,200 seed/procedure runs and at most 60,010 fits; 256 MiB dense-array guard |

**Macro-F1** gives each delay-severity class equal importance.
**Delayed-flight warning precision** measures how often a moderate/severe warning
corresponds to an actual delay of at least 15 minutes; it does not establish
correct severity. Recall, class-specific metrics and confusion matrices remain
visible alongside it.

This baseline compares encodings, scalings and projections with a fixed full
feature set. It is not a claim of a trained winning recipe, achieved flight-data
scores or a deployed release. The expanded workload still requires measured
runtime/RAM evidence for the existing 90-minute Delivery environment.
Only logistic is selected now, so one finalist is evaluated on Q4. Adding model
families enables the best-of-each-model tournament. Q4 is **selection/validation
data**, not an independent final test, because it determines the deployment winner.

To select this configuration for Delivery, set
`LAIA_TRAINING_CONFIG=configs/training/baseline_delivery.json`. The release flow
starts after a reviewed PR is merged into `develop`; it registers the selected
winner in MLflow and pins that exact model/version for Staging. See
[baseline usage and preflight](docs/usage/6_BASELINE_DELIVERY.md).

**New user? Start with [the usage guide](docs/usage/0_START_HERE.md).**

## Current state and evidence

The current system includes:

- Leakage-aware BTS acquisition/sampling and configurable raw-feature extraction.
- A training-only descriptive feature notebook, separate from predictive evaluation.
- One shared chronological engine for 14 CPU model families, date/clock/scaler/
  whole-source feature exclusions, numeric/all PCA or LDA, optional per-model grids and
  configurable sampling seeds.
- Complete-seed/fold macro-F1 ranking, optional explicit quality floors,
  development-selected family finalists and Q4 winner selection for Delivery.
- Configurable Delivery with explicit training JSON, optional experiment tracking,
  MLflow exact-winner registration and matching-version Staging approval.
- Flask ordered batch `/classify`, loaded-config OpenAPI, readiness and trusted
  full-predictor inference.
- Opt-in durable prediction spool, authenticated forwarding, delayed labels,
  airline/origin reports, drift and Prometheus/Grafana/Alertmanager configuration.
- Contextual library/script/test packages; obsolete Iris application/model/tests
  retired. **DVC is not implemented.**

### Why these design decisions were made

| Decision | Reason and consequence |
| --- | --- |
| Keep the notebook descriptive and model comparison in the shared engine | A feature's usefulness depends on the classifier and representation. The notebook produces raw-feature evidence; controlled experiments establish predictive effects without mixing exploration with deployment selection. |
| Compare feature representations for each model instead of assuming one encoding is best | Date and clock features are evaluated as categorical, numerical and cyclical representations, alongside the configured scalers and optional PCA/LDA. Chronological development scores select the best complete recipe for each model family. After development-only final search/refit, Q4 compares those fixed family champions and selects the deployment winner. No encoding is presumed universally best; only declared alternatives are tested. |
| Preserve chronological whole-date folds | Future flights must be predicted from earlier data. Random splits could mix future information or same-date patterns into training. Vocabulary, scaling, projections and grids are learned only within training partitions. |
| Separate inner hyperparameter search from outer evaluation | Choosing parameters on the outer validation labels would inflate their evaluation score. Inner folds tune; later outer folds assess that tuning procedure. |
| Compare several sampling seeds with fixed classifier randomness | This exposes sensitivity to the retained flight sample without also changing classifier randomness. Every seed must complete; the system does not deploy the luckiest seed. |
| Rank by macro-F1, with optional explicit warning-quality floors | Macro-F1 gives all three classes equal importance, unlike majority-dominated accuracy. Warning precision does not guarantee correct severity, so class metrics, recall and confusion matrices remain visible. Empty minima are an explicit no-floor policy, not an 80% guarantee. |
| Export one final full predictor and its exact configuration | Serving must use the same extraction, vocabulary, scaler, projection and classifier as training. A new recipe requires a new fit, not editing a deployed JSON or retrieving a mutable registry alias. |
| Support CPU models and bounded workloads | The intended runtime is shared VM infrastructure. Dense projections, covariance methods and large grids can exceed available RAM/time; explicit budgets and measured pilots precede expansion. |

The configuration exposes these choices so an experiment is reproducible and
reviewable. They are not a claim that one feature recipe, projection or model is
universally best.

## Architecture and file ownership

```text
Official BTS ZIPs + local manifest
    -> eligible completed-flight sampling / training-only feature evidence
    -> reviewed configs/training/<name>.json
    -> chronological outer evaluation (+ inner grids)
    -> complete-fold/seed aggregate ranking + declared minima
    -> one development-selected recipe per family -> final development search/refit
    -> shared Q4 comparison of frozen finalists -> exact selected model/config/report
    -> explicit MLflow tracking/registration
    -> exact runtime-only image -> Staging verification/version approval
    -> separately reviewed main promotion -> exact staged image (no retrain)
    -> optional durable prediction events + delayed-label monitoring
```

| Location | Responsibility |
| --- | --- |
| [laia_flights/data/](laia_flights/data/) | Archive rows, eligible labels/splits, reservoirs and counts |
| [laia_flights/features/](laia_flights/features/) | Schema/validation/extraction, recipes, descriptive studies/plots |
| [laia_flights/models/](laia_flights/models/) | Full raw-record predictor and 14-family registry |
| [laia_flights/training/](laia_flights/training/) | Admission, preprocessing/projections, folds/grids/metrics/ranking/refit |
| [laia_flights/serving/](laia_flights/serving/) | API factory and dynamic contract |
| [laia_flights/monitoring/](laia_flights/monitoring/) | Identity, store, delayed reports, authenticated transport/service/sink |
| [scripts/](scripts/) | Thin CLI contexts: data/training/tracking/deployment/monitoring/fixtures |
| [tests/](tests/) | Mirrored contexts, including native image and MLflow acceptance |
| [configs/](configs/) | Stable runtime field contract and named training matrices/schema |
| [notebooks/](notebooks/) | Feature-only analysis |
| [deploy/](deploy/) | CPU training image and monitoring deployment configuration |
| [.github/workflows/](.github/workflows/) | Four release stages |
| [docs/usage/](docs/usage/) | Current operating instructions; topic folders preserve chronological evidence |

Use `python -m scripts.<context>.<command>`, not retired flat script paths.
Four narrow legacy modules (`model`, `experiments`, `research`, `research_models`)
remain solely for trusted fitted-class compatibility. Root
[flight_app.py](flight_app.py) is the serving CLI.
See [full layout](docs/usage/4_REPOSITORY_AND_DOCUMENTATION.md).

## Local setup

Prerequisites: repository access, your own GitHub SSH authentication, Python 3.10;
Docker only for container workflows. Open the actual repository root in VS Code.
For a **new** directory/environment:

```bash
git clone --branch develop git@github.com:LAIA-Project/LAIA.git
cd LAIA
git status --short --branch
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-flight-dev.txt
python -m pip check
```

Windows activation: `.venv\Scripts\Activate.ps1`. Existing checkouts/environments
must be inspected/preserved, not replaced. Do not copy another project's `.git`.

| Dependency manifest | Use |
| --- | --- |
| [requirements.txt](requirements.txt) | Pinned inference/model CPU runtime |
| [requirements-experiments.txt](requirements-experiments.txt) | Runtime plus training schema dependency |
| [requirements-dev.txt](requirements-dev.txt) | Software test/lint/type/schema tools |
| [requirements-flight-dev.txt](requirements-flight-dev.txt) | Full development/notebook dependencies |
| [requirements-tracking.txt](requirements-tracking.txt) | Optional MLflow SDK; install for explicit tracking |
| [requirements-monitoring.txt](requirements-monitoring.txt) | Monitoring service runtime |

All models use CPU; supported boosting configs reject GPU devices.
Linux XGBoost/LightGBM native dependencies include `libgomp1` in supplied images.
MLflow clients are not required by serving.

## Data, labels and legal predictors

Assignment source: [flight MLOps assignment](docs/assignment/mlops_project_flight.v1.1.pdf).
Develop on eligible BTS 2022-2023 completed flights using only information known
before scheduled departure. Labels from arrival delay are:

| Label | Arrival delay |
| --- | --- |
| `on_time` | <15 minutes |
| `moderate_delay` | >=15 and <60 minutes |
| `severe_delay` | >=60 minutes |

Cancelled/diverted/unusable-label rows are excluded with counts.
Model predictors must not include actual departure/arrival/delay causes or
unverified aircraft assignment.

| Cleared source | Meaning |
| --- | --- |
| `FL_DATE` | Published date; month/day-of-month/day-of-week, optional ordinal trend |
| `OP_UNIQUE_CARRIER` | Scheduled carrier identity |
| `ORIGIN`, `DEST` | Scheduled airports, nominal categories |
| `CRS_DEP_TIME` | Origin-local scheduled HHMM departure |
| `CRS_ARR_TIME` | Destination-local **scheduled** HHMM arrival |
| `CRS_ELAPSED_TIME` | Scheduled duration in minutes |
| `DISTANCE` | Route miles |

The project baseline uses all eight predictor groups listed above. Use
`drop_sources` to exclude a group and all features derived from it.

To compare candidates fairly, development sampling and Q4 evaluation use a
shared population with valid inputs for all eight groups. Flights with missing
or invalid scheduled-arrival times are therefore excluded even if a candidate
does not use arrival as a predictor; these exclusions are recorded in the
population counts.

Scheduled departure and arrival times use their respective airports' local
clocks. Use the published `CRS_ELAPSED_TIME` for flight duration rather than
subtracting those clock times.

Downloader:

```bash
python -m scripts.data.download_bts --output data/raw/bts \
  --partition 2022-01 --partition 2022-02 --workers 2
```

No partitions means all 24 months, including Q4; request explicit pre-Q4 months
for development. It discovers official links, verifies archive/schema/partition
and stored hashes, retains ZIPs/full columns and writes a local manifest.
Data/artifacts remain ignored, not committed. See
[data and training](docs/usage/2_FEATURES_AND_TRAINING.md).

## Feature-only notebook

[01_flight_feature_analysis.ipynb](notebooks/01_flight_feature_analysis.ipynb)
performs **descriptive feature analysis**.
It reports availability/leakage, missingness, distributions, associations/effect
sizes/BH corrections, Spearman redundancy and monthly/carrier/origin support.
It does not fit classifiers/scalers/PCA/LDA, select encodings or register models.

Select the project kernel, declare sample/seed/input before examining results,
run all cells and retain source outputs empty. Controls:

| Environment variable | Meaning |
| --- | --- |
| `LAIA_NOTEBOOK_INPUTS` | Optional explicit JSON array of input paths |
| `LAIA_NOTEBOOK_SAMPLE_LIMIT` | Positive training reservoir cap, default 2,000 |
| `LAIA_NOTEBOOK_SEED` | Prespecified sample/display seed, default 42 |
| `LAIA_NOTEBOOK_OUTPUT_DIR` | Fresh output directory; otherwise ignored timestamped artifacts |

Default manifest must cover 24 months but only 2022 training files are opened.
Explicit subsets are labeled as such. Future labels are withheld before eligibility.
The last cell accepts reviewer plus `consider`/`exclude` and rationale for every
raw source; shortlist adoption is **manual**, not automatic training configuration.
Translate hypotheses into controlled experiments, not p-value-based claims.
See [notebook instructions](docs/usage/2_FEATURES_AND_TRAINING.md#2-feature-only-notebook).

## Configurations: models, features, projections, grids and seeds

### Runtime contract versus experiment matrix

[configs/flight_features.json](configs/flight_features.json) defines raw types/
aliases/availability, labels, request validation/limits and profile extraction.
Its source default is frozen `categorical_robust`, with robust duration/distance
and unscaled categorical carrier/airports/date/hour/minute.

[configs/training/](configs/training/) JSON files choose evaluation procedures.
The engine creates each recipe and exports the winner's actual fitted config.
Changing either source file does **not** change an existing deployed model;
model/config fingerprints and file checksums prevent silent skew.

| Training key | Configuration |
| --- | --- |
| `models` | Any explicit subset of 14 names, fixed `parameters`, optional per-model `search` |
| `features.date_encodings` | `numeric`, `categorical`, `cyclic`, `cyclic_trend` |
| `features.clock_encodings` | `numeric`, `categorical`, `cyclic` |
| `features.numeric_scalers` | `standard`, `robust`, `maxabs`, `none` |
| `features.drop_sources` | One whole-source ablation set; separate files for different sets |
| `representations` | `none`/`pca`/`lda`, `numeric`/`all` scope, valid components |
| `validation` |2022-only/pre-Q4 pooled period, five outer folds, optional inner folds, sampling/classifier/final seeds, cap |
| `selection` | Aggregate macro-F1 plus optional warning/severe precision/recall minima |
| `resources` | Dense-array/procedure/fit bounds; optional measured time estimates/between-fit budget |
| `export_models` | Evaluate only or final search/refit/export; Q4 selection refits one champion per family |

Dates use month/day-of-month/day-of-week, omitting year; cyclic parts use sin/cos,
`cyclic_trend` adds ordinal days since 2022-01-01 (**not UTC epoch**).
Clocks use separate hour/minute for numeric/categorical, or minute-of-day sin/cos.
Carrier/airports always remain nominal. Scaling applies to numeric coordinates
before projection; one-hot indicators remain unscaled.

PCA supports integer count or variance fraction; LDA is supervised with up to 2
components for three classes. Numeric-only projection preserves separate one-hot
columns; full projection includes them and can be expensive. Every learned
transform fits only inside the appropriate training fold.

### Model families

`logistic`, `mdc`, `mahalanobis`, `lda`, `fisher_lda`, `gaussian_nb`, `qda`,
`knn`, `svm`, `tree`, `forest`, `adaboost`, `xgboost`, `lightgbm`.

Gaussian LDA classifier (`lda`), equal-prior projection-plus-centroid Fisher rule
(`fisher_lda`) and LDA preprocessing are separate choices. Mahalanobis uses
pooled within-class Ledoit-Wolf covariance, not QDA's class-specific covariance.
MDC/Mahalanobis/Fisher/default SVM have no probabilities; reports do not invent them.

### Configure a chosen model subset: a complete example

Create a named JSON under [configs/training/](configs/training/), for example
`configs/training/my_comparison.json`. The following is a **complete illustrative
configuration**, not an adopted release workload. It compares logistic regression
with a fixed decision tree, using two date encodings and two clock encodings:

```json
{
  "version": 1,
  "models": [
    {
      "name": "logistic",
      "parameters": {"max_iter": 1500},
      "search": {
        "enabled": true,
        "param_grid": {"C": [0.1, 1.0, 10.0]}
      }
    },
    {
      "name": "tree",
      "parameters": {"max_depth": 6, "min_samples_leaf": 10},
      "search": {"enabled": false, "param_grid": {}}
    }
  ],
  "features": {
    "date_encodings": ["categorical", "cyclic"],
    "clock_encodings": ["categorical", "cyclic"],
    "numeric_scalers": ["robust"],
    "drop_sources": ["CRS_ARR_TIME"]
  },
  "representations": [{"kind": "none", "scope": "numeric"}],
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
    "max_runs": 40,
    "max_fits": 1200
  },
  "export_models": true
}
```

This makes **8 procedures**: 2 models x 2 dates x 2 clocks x 1 scaler x
1 representation. Each is evaluated on the same five sampling seeds and
five outer folds. Hyperparameter trials are **inside** a procedure's tuning, not
additional independently ranked outer candidates.

#### 1. Choose which models run

Only entries in `models` run. Remove `tree` to evaluate logistic alone; replace or
add entries using the registry names above to compare another subset. To run all
families, use the explicit list in [all_models.json](configs/training/all_models.json);
there is no `"all"` model name.

`parameters` contains fixed estimator settings, merged with registry defaults.
For example, tree `max_depth` controls tree complexity; logistic `C` controls
inverse regularization strength. Parameter names are model-specific: copying
logistic `C` into a tree entry is invalid. Model names must be unique in a file;
compare alternative settings through that model's grid or separate configurations.

#### 2. Choose the features and their encodings

The feature lists form a Cartesian product, not paired alternatives by position:

- **Use only the reference recipe:** set dates to `["categorical"]`, clocks to
  `["categorical"]`, scaler to `["robust"]`, and `drop_sources` to `["CRS_ARR_TIME"]`.
- **Compare date encodings:** add `"numeric"`, `"cyclic"` or `"cyclic_trend"` to
  `date_encodings`; each runs with every declared clock/scaler/model combination.
- **Compare clock encodings:** use any subset of `"numeric"`, `"categorical"`,
  `"cyclic"` in `clock_encodings`.
- **Compare scaling:** add `"standard"`, `"maxabs"` or `"none"` to
  `numeric_scalers`. This scales numeric coordinates, not one-hot indicators.
- **Use scheduled arrival:** it is included by default and uses the same clock
  encoding as departure. Exclude it with `"CRS_ARR_TIME"` in `drop_sources`,
  just like any other predictor group; compare separate files for ablation.
- **Remove raw predictors:** set `drop_sources`, for example `["DISTANCE"]`.
  Every derived feature of those sources is removed for all procedures in the
  file. Compare another file with `[]` to measure that ablation. Do not list
  derived names such as `month`; dropping `"FL_DATE"` removes its whole group.

Carrier and airport identities remain categorical regardless of date/clock
choices. Avoid modifying [the runtime contract](configs/flight_features.json)
for these experiments: the shared engine builds recipes from the training JSON.

To compare projections, expand `representations`, for example:

```json
"representations": [
  {"kind": "none", "scope": "numeric"},
  {"kind": "pca", "scope": "numeric", "components": 0.95},
  {"kind": "lda", "scope": "all", "components": 2}
]
```

This triples the example's procedures. Numeric PCA preserves separate one-hot
columns; full-matrix LDA includes them and uses training labels. Representation
`lda` is not the same setting as model `"name": "lda"` or `"fisher_lda"`.
For the categorical reference, numeric projection sees only duration/distance.

#### 3. Set sampling and classifier seeds deliberately

The example's `seed_count: 5` and `base_seed: 42` expand to sampling seeds
42, 43, 44, 45, 46. To use ten or twenty consecutive seeds, change only
`seed_count` to 10 or 20, then revise the resource budget from the new dry-run.
For an explicit nonconsecutive list, replace **both** count/base keys with:

```json
"seeds": [42, 100, 202, 303, 404]
```

Do not combine the two forms. Sampling seeds vary the reservoir of retained
flights, not the date ordering. `max_per_split` caps each historical split's
retained rows; pooled development can retain up to twice that number.

`classifier_seed` stays fixed during outer evaluation and inner/final searches.
This isolates sampling sensitivity from estimator randomness; it is not a grid
hyperparameter. `final_refit_seed` separately fixes the final development sample
and each family's final classifier fit. Deterministic models have no random-state
setting. The system averages complete seeds and deploys one newly refitted winner,
not an ensemble or the model from the highest-scoring seed.

#### 4. Enable or disable grid search per model

The example searches three logistic `C` values, but evaluates the tree at its
fixed settings. To search tree depth and leaf support instead:

```json
"search": {
  "enabled": true,
  "param_grid": {
    "max_depth": [4, 6, 10],
    "min_samples_leaf": [5, 10]
  }
}
```

That is **6 trials**, all combinations of the two parameter arrays. Each trial
fits preprocessing and the classifier afresh in every inner chronological fold.
The best complete inner mean macro-F1 selects parameters for an outer-training
refit; only then is the later outer fold scored. Different outer folds can
legitimately select different settings.

Grid values override fixed `parameters` for that trial. To disable search, use
`"search": {"enabled": false, "param_grid": {}}`; setting `enabled` false while
leaving a nonempty grid is rejected. Enabled empty grid means one fixed-setting
inner trial. All model families support this protocol, but their valid parameter
names differ. `random_state` is not searchable: use the validation seed controls.
`inner_folds` defaults to three and needs sufficient earlier whole dates/classes.

#### 5. Choose evaluation-only versus final export and warning policy

`export_models: false` saves comparison reports without a final model fit.
`true` permits final search/refit/export. Delivery additionally requires
`selection.q4_comparison`: development validation selects the best complete
recipe for each configured model family, each is searched/refitted on the fresh
development sample, and Q4 selects among these frozen finalists. Without this
setting, research exports retain development-only global-winner selection.
Neither automatically deploys from a local experiment.

The baseline evaluates **all eligible Q4 flights** with bounded inference batches.
To cap the same shared population for every finalist, use:

```json
"q4_comparison": {"seed": 42, "max_rows": 10000}
```

Place this inside `selection`. Omit `max_rows` for full Q4; explicit `null`,
zero or negative values are invalid. The seed controls capped reservoir sampling,
not a best-seed search. Q4 never fits preprocessing, classifier parameters or
thresholds. It is selection data, so its winner score is not an unbiased test.

The example explicitly has **no minimum performance floor**. To enforce warning
quality, replace the empty minima with development-calibrated values, for example:

```json
"selection": {
  "metric": "macro_f1",
  "minimum": {"delay_precision": 0.8, "delay_recall": 0.1},
  "q4_comparison": {"seed": 42}
}
```

These numbers are illustrative, not adopted thresholds. Minima filter eligible
aggregate procedures and Q4 finalists; macro-F1 ranks those remaining. If a family
has no complete eligible development recipe, or no Q4 finalist passes, there is no
winner export. Delay precision combines moderate/severe warnings, so also inspect
severity precision and the confusion matrix. Missing policy is not equivalent to
explicitly empty policy for Delivery admission.

#### 6. Validate the exact file and count the workload before fitting

After saving the complete example as `configs/training/my_comparison.json`:

```bash
python -m check_jsonschema --schemafile configs/training/schema.json \
  configs/training/my_comparison.json
python -m scripts.training.run_experiments \
  --experiment configs/training/my_comparison.json --dry-run
```

The example plans 40 seed/procedure runs, **200 outer fits + 900 inner
fits + 9 final-search fits + 2 family refits = 1,111 fits**, followed by
full-Q4 inference for both finalists. The fixed tree needs no final grid.
`max_runs: 40` and `max_fits: 1200` admit this example, not arbitrary expansions.
Adding models/features/projections/grid trials or seeds increases the workload;
inspect the dry-run and set a measured budget, rather than bypassing a rejection.

To make it the reviewed automated training configuration, first check Delivery
admission with `scripts.training.delivery --training-config <file> --dry-run`,
then separately authorize setting GitHub variable `LAIA_TRAINING_CONFIG` to that
exact checked-out filename. Editing the JSON alone neither changes that variable
nor changes an already deployed model. For actual local execution/tracking and
the release chain, follow the sections below.

### Examples and budgets

| Config | Purpose | Current fit upper bound |
| --- | --- | ---: |
| [delivery.json](configs/training/delivery.json) | Bounded fixed logistic, five seeds, export, explicit empty minima | **26** |
| [baseline_delivery.json](configs/training/baseline_delivery.json) | Logistic C grid; all date/clock encodings/scalers, scheduled arrival, no projection/numeric-full PCA/LDA, five seeds, winner export | **60,010** |
| [unified_training.json](configs/training/unified_training.json) | Four families with nested grids, no export | **925** |
| [logistic_feature_grid.json](configs/training/logistic_feature_grid.json) |36 date/clock/scaler procedures, no projection/export | **900** |
| [all_models.json](configs/training/all_models.json) |14 families x 5 projection choices, fixed settings, export | **1,751** |

Copy/edit a reviewed named file; do not treat a research example as Delivery-ready.
Validate/count before data reads:

```bash
python -m check_jsonschema --schemafile configs/training/schema.json \
  configs/training/delivery.json
python -m scripts.training.delivery \
  --training-config configs/training/delivery.json --dry-run
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json --dry-run
```

`max_runs` counts seed/procedure pairs; `max_fits` includes outer/inner/final
search/refit for each finalist and is mandatory for search/Delivery. Q4 inference
adds time but not fits. Dense bounds do not cap total RSS; `max_seconds` checks
between fits and Q4 batches, not during native execution.
Start real commissioning with 26 fits and measured capacity, not the entire matrix.
See [complete configuration instructions](docs/usage/1_CONFIGURATION.md).

The requested logistic comparison baseline is
[baseline_delivery.json](configs/training/baseline_delivery.json).
It ranks development macro-F1 within each family, compares frozen champions on
full eligible Q4, reports delayed-flight warning precision (also the first
tie-break), keeps explicit no-minima policy and exports one final winner.
See [baseline release instructions](docs/usage/6_BASELINE_DELIVERY.md) for exact
choices, workload and MLflow/Staging pinning. To select it for shared Delivery,
the separately authorized repository variable must point to that exact filename.
PR CI validates; **merge to develop and successful push CI** admit deployment,
not an unmerged PR. The baseline now includes scheduled arrival, all four scalers
and nested logistic `C:[0.1,1.0,10.0]` search. Real VM capacity and completion
within the current 90-minute workflow limit for 60,010 fits remain unmeasured.

## Training, ranking and one final model

For an authorized experiment on existing actual archive paths and a fresh output:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json \
  --data data/raw/bts/your-development-archive.zip \
  --output artifacts/my-reviewed-experiment
```

The archive name is a placeholder. Sufficient whole-date/all-class support is
required inside both outer and inner partitions; no random-split fallback.

The shared engine samples declared development, sorts whole dates into six
near-equal blocks, performs five expanding-window outer evaluations and, when
enabled, searches only inner training partitions. All vocabularies/scalers/
projections/covariance/classifiers are fold-fitted.

Only complete procedures across **every seed/fold** qualify. Rank equal-fold/
equal-seed aggregate **macro-F1**, tie-break by delayed precision, severe recall,
name. Report class precision/recall/F1, accuracy, warning metrics, confusion matrix,
supported probability metrics and airline/origin support. Sparse groups below 30
are marked insufficient. No in-sample training score ranks the winner.

**Explicit `selection.minimum:{}` means no quality floor**, as requested, even
below 80% delay-warning precision. Configured minima still gate; Delivery rejects
missing explicit selection/minimum. Warning precision collapses moderate/severe:
it does not guarantee correct severity. Recall remains visible.

Delivery selects one best development recipe per family, resamples pre-Q4
development with the final seed, performs each champion's fresh inner search and
refit, then evaluates all frozen finalists on the same full/capped Q4 population.
Q4 macro-F1 selects the best of the best, with delay precision, severe recall and
name breaking ties. There is no Q4 retraining or retuning.
It saves `finalists/<model>/` bundles, `q4-comparison.json`, Q4 population counts/
hash/role and `selected/predictor.joblib`, `feature_config.json`, `report.json`,
plus `summary.json`, `ranking.csv`, source/input hashes and seed/fold/grid traces.
Keep the matched bundle, not only the classifier. Partial failures stay recorded;
an incomplete procedure cannot win. A failed refit/registration has no fallback.
The experiment CLI reports partial failures nonzero.
Q4 is historically inspected and now explicitly selection/validation data.
`test_evaluated: false` refers to independent final-test evaluation; separate
Q4-selection evidence records the metrics actually measured. Classification
metrics/confusion matrices/subgroups are accumulated exactly across batches;
log-loss is streamed for probability-capable models. Q4 AUC/AP are explicitly
unavailable in streaming mode rather than retaining all probability rows.

Local experiments do not deploy. Tracking requires explicit `--track` with
experiment/model/release names and optional SDK/auth; see
[training guide](docs/usage/2_FEATURES_AND_TRAINING.md).
The separate `scripts.training.train_flights` command is a frozen logistic/dummy
train-only reference with disjoint validation; `train_candidates` is legacy
fixed-policy regression, not current Delivery.

## Serving and the batch API

Only load a full predictor from your **own trusted training**; joblib/pickle
can execute code. The Iris artifact is retired. Host-process example:

```bash
python flight_app.py \
  --model artifacts/my-reviewed-experiment/selected/predictor.joblib \
  --config artifacts/my-reviewed-experiment/selected/feature_config.json \
  --host 127.0.0.1 --port 8001
curl --fail-with-body -sS http://127.0.0.1:8001/classify \
  -H 'Content-Type: application/json' \
  -d '{"instances":[{"FL_DATE":"2023-03-15","OP_UNIQUE_CARRIER":"AA","ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":800,"CRS_ARR_TIME":1050,"CRS_ELAPSED_TIME":350,"DISTANCE":2475}]}'
```

Output shape: `{"classifications":["on_time"]}` (illustrative label, not a result).
Order/count match input, including repeats; entire batch validated before success.
Date is ISO, HHMM 800 means 08:00, duration minutes, distance miles. Arrival-enabled
profiles also require scheduled `CRS_ARR_TIME`; loaded `/openapi.json` is authority.
Root accepts only `instances`; default extra row fields are ignored, not predictors.
Current source limits 1,000 rows/2,000,000 request bytes.

`/health`200 means ready;503 means model absent or monitoring storage unready.
Invalid input/JSON 400, wrong media 415, oversized request 413; monitored persistence
failure 503. No model startup does not load an old pickle or become prediction-ready.
Optional `--config` must match the embedded model config; omit it to use that config.

For a **synthetic local image smoke**, not a real flight performance demo:

```bash
LAIA_WORK=$(mktemp -d)
python -m scripts.fixtures.train_flight_fixture --output "$LAIA_WORK/model.pkl"
python -m scripts.deployment.prepare_build_context \
  --model "$LAIA_WORK/model.pkl" --output "$LAIA_WORK/context"
docker build --tag laia:local "$LAIA_WORK/context"
docker run -d --name laia-local --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=64m --cap-drop ALL \
  --security-opt no-new-privileges --cpus 1 --memory 1g --pids-limit 256 \
  -p 127.0.0.1:8000:8000 laia:local
python -m scripts.deployment.smoke_api --url http://127.0.0.1:8000
```

For a real export pass its exact config to context preparation. Runtime context
contains only approved recursive Python, requirements, entry point, model/config and
Docker definitions; docs/Git/data/credentials/MLflow client are excluded.
Never publish a whole-checkout context. Image is nonroot UID/GID 10001 and loads
once, no startup training. Flask remains the current server, not final WSGI/TLS
production acceptance. Inspect existing container ownership before replacing it;
cleanup only your own container/image/context. See [serving](docs/usage/3_SERVING.md).

## MLflow and release workflows

The **engine** selects by aggregate metrics; MLflow logs/registers that selection.
It does not independently search/choose a best model. Registration is one exact
trusted joblib/config/report bundle, not a pyfunc serving model.

| Stage | Actual local trigger | Behavior |
| --- | --- | --- |
| [CI](.github/workflows/1_ci.yml) | PR to **develop**, develop push, manual | Hosted tests/schema/lint/types/images/monitoring; no publication |
| [Delivery](.github/workflows/2_delivery.yml) | Successful same-repository **push CI on develop** | `flight-training`; exact SHA, config/dry-run, acquire/train/track/register, exact image candidate |
| [Staging](.github/workflows/3_staging.yml) | Successful Delivery | `flight-staging`; digest/config/model/source checks, persistent smoke/record/cleanup, matching version alias |
| [Deployment](.github/workflows/4_deployment.yml) | **Push to main, automatic** | `flight-production`; exact staged tree/digest, rollback attempt, no retrain |

Required repository configuration: `LAIA_TRAINING_CONFIG` reviewed regular JSON
basename under `configs/training/`; `MLFLOW_TRACKING_URI`,
`MLFLOW_EXPERIMENT_NAME`, `MLFLOW_MODEL_NAME`; private secrets
`MLFLOW_TRACKING_USERNAME`, `MLFLOW_TRACKING_PASSWORD`.
Confirm current approved endpoint/route/auth, not an old IP. Delivery real CLI
also requires release identity; workflow supplies exact tested source SHA.
Old `MODEL_MIN_*`/`MODEL_SELECTION_MODE` settings do not control current training.

Delivery requires exports, pooled development, explicit Q4 comparison,
selection/minimum (empty allowed), explicit
max_fits; isolated CPU image/schema admission happens before BTS acquisition.
Current training limits 4 CPU/4GiB/256pids/90 workflow minutes are ceilings, not
proof of VM headroom. Model and feature-config **file-byte** checksums bind root
exports, image, candidate and registered version; Staging approves only that version
after checks. No mutable alias chooses packaged bytes.

Default-branch `workflow_run` publication needs a deliberate bootstrap: updating
develop alone may execute old definitions; changing main can automatically
attempt production. Never silently disable/enable/merge/dispatch to test it.
Main promotion requires matching staged source tree; **docs changes alter it too**.
No retraining or manufactured artifact match on main.
See [operations](docs/usage/5_OPERATIONS.md) and
[current Delivery](docs/cicd/7_CONFIGURABLE_DELIVERY.md).

## Monitoring

Opt-in inference `--monitor-db` records request statuses/latencies and predictions
in durable SQLite; optional `--monitor-read-token-file` protects producer metrics.
Authenticated shipper forwards to central ingestion. Labels join by scheduled
flight identity/availability time, not assumed immediate truth; unmatched/
cancelled/diverted labels are reported. Model/severity/carrier/origin reports,
drift and dashboards retain support/pending-label boundaries.

Synthetic local demonstration:

```bash
python -m pip install -r requirements-monitoring.txt
python -m scripts.monitoring.monitoring demo --output artifacts/my-monitoring-demo
```

Fresh output only. Full local Compose/secret initialization is documented in the
[operator guide](docs/monitoring/1_LOCAL_MONITORING.md); configured ports are
loopback 8000 API,8002 monitor,3000 Grafana,9090 Prometheus,9093 Alertmanager.
Secrets must remain private with correct Linux bind permissions; never log values.
Deployment topology is documented VM1 training/staging, VM2 production, VM3 monitoring,
**not verified current hosts**. Drift windows/reference, delayed-label format,
host alerts/external notification and VM provisioning still need acceptance.
See [monitoring architecture](docs/monitoring/0_ARCHITECTURE.md) and
[open findings](docs/memory/OPEN_FINDINGS.md).

## Validation and troubleshooting

```bash
python -m pytest -q
python -m ruff check .
python -m mypy
python -m check_jsonschema --schemafile configs/flight_features.schema.json \
  configs/flight_features.json
```

Run relevant test contexts first for implementation changes; full suite includes
opt-in skips. Actual Docker/MLflow acceptance requires separate tools/dependency
setup and owned temporary resources. Documentation-only changes need link/path/
preservation checks, not real training or a repeat of expensive image tests.

| Failure | First check |
| --- | --- |
| Missing config or rejected Delivery | Path, export, explicit selection/minimum, max_fits |
| Excess fit/dense budget | Reduce reviewed matrix; measure before enlarging |
| Insufficient chronological support | Date/class counts inside earliest training window; no random fallback |
| Failed grid/convergence/ineligible winner | Saved complete trial/fold/minima trace; no partial-success ranking |
| API 400/config mismatch | Loaded contract, raw dates/HHMM/aliases, exact fitted config |
| Health 503 | Trusted model readiness and enabled monitoring writeability |
| Native/MLflow failures | Pinned runtime/libgomp1 and private host/container auth/route |
| No staged production match | Exact source tree/digest/run/default-branch definition |

Detailed examples/acceptance limits: [operations](docs/usage/5_OPERATIONS.md).

## Documentation organization

All narrative documentation belongs under docs. Topic folders remain contextual;
existing narrative files were prefixed **`0_`, `1_`, ... oldest to newest within
each immediate folder**, using documented creation/session dates and earliest
Git additions when original dates are unknown. Nested contexts restart at 0;
ties use known sequence or basename. Numbers are not zero-padded: use natural
sorting for 10+ files.

[Rename map](docs/usage/documentation-renames.tsv) records every old/new path
and chronology evidence. Original PDF/minutes bytes are preserved; current local
narrative references repaired. Protected assignment/memory/MEMORY_RULES, credential
note and stable JSON/TSV interfaces were not renamed. Old paths in protected
historical records are intentionally navigated through the map, not rewritten.

| Context | Navigation |
| --- | --- |
| Current instructions | [usage/](docs/usage/) |
| Original requirements | [assignment/](docs/assignment/) |
| Data/feature studies | [feature-engineering/](docs/feature-engineering/) |
| Shared training semantics | [model-development/](docs/model-development/) |
| CI/CD history/current integration | [cicd/](docs/cicd/) |
| Monitoring | [monitoring/](docs/monitoring/) |
| General plans/layout | [planning/](docs/planning/) |
| Meeting originals | [meetings/](docs/meetings/) |
| Historical infrastructure | [vm/](docs/vm/) |
| DVC future context | [dvc/](docs/dvc/) |
| Protected history/state | [memory/](docs/memory/) |

Old Iris/freeze/VM reports remain historical, not executable current recipes.
Previous Stage 7 commit proposal/scope is **superseded for approval** by these
renames/new guides/README; any commit needs a fresh exact-file proposal.

## AI-assisted development and shared context

This project is prepared to work with AI models that assist the group in
development, analysis, testing and documentation. [AGENTS.md](AGENTS.md) provides
a shared entry point for compatible assistants, connecting their work to the
repository's automated memory and context-saving/retrieval process.

When an assistant loads and follows that entry point, it records the interaction,
work performed, decisions and verification evidence in [project memory](docs/memory/).
In later sessions, it retrieves the current project state and relevant records
before continuing. This helps all group members resume work with a shared account
of what was done, why decisions were made and what remains unresolved, rather
than relying on one person's chat history or repeatedly supplying the same context.

The records are repository-based, attributable and portable between contributors
and compatible AI tools. Sharing them through the project's normal version-control
workflow supports handoffs and preserves the reasoning and evidence needed to
understand and defend the system.

This is assistant-driven automation, not a continuously running synchronization
service or an intrinsic memory shared by every AI provider. It depends on the
assistant loading the project context and on contributors sharing updated records.
AI models support development; the group remains responsible for reviewing their
work, validating results and understanding the complete project.
