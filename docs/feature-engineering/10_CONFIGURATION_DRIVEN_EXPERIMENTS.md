# Configuration-driven model and feature experiments

> **Historical November engine guide.** For current commands, local/VM
> responsibilities, chronological populations and the complete rationale from
> top-k through temporal and later operational studies, use the
> [lifecycle guide](../planning/PROJECT_LIFECYCLE.md).
> Current Delivery evaluates frozen local artifacts through
> `scripts.training.frozen_delivery`; the VM-training statements below describe
> the earlier configurable route, not fitting performed by today's workflow.
> The current notebook has descriptive cells plus final local training/export
> cells; it no longer exports its old shortlist/top-k policy.

Requester: **jnmonsanto, 7–8 November 2026**. Shared chronological evaluation
is implemented through Stage 3. MLflow registration requires explicit opt-in;
no deployment or final-test selection occurs from a local research run. Approved
Stage6 now uses this engine for [configurable Delivery](../cicd/7_CONFIGURABLE_DELIVERY.md)
with an explicitly selected export-enabled file.

## What was frozen, and where it is called

The source default was revised on 8 November to include all eight legal source
groups, including scheduled arrival. Existing fitted models keep their embedded
configurations. `scripts.training.delivery` selects an aggregate winner using the
chosen training JSON; the old fixed-policy trainer remains a legacy reference.

The [frozen baseline](9_FROZEN_BASELINE_CONFIGURATION.md) is a default and an
explicit training policy, not a filesystem lock or cryptographically immutable
recipe:

1. [`flight_features.json`](../../configs/flight_features.json) selects
   `active_profile: categorical_robust` and defines twelve logical features, including scheduled arrival hour/minute.
2. [`features.py`](../../laia_flights/features/__init__.py) exposes `FROZEN_PROFILE` and
   extracts/validates raw inputs from the selected profile.
3. [`model.fit_baseline`](../../laia_flights/models/predictor.py) recognizes that profile
   with logistic regression and calls
   [`fit_frozen_baseline`](../../laia_flights/training/representations.py).
   It requires seed 42 and rejects nonconvergence. The frozen helper supplies
   robust scaling and logistic `max_iter=1500, random_state=42`.
4. [`train_flights.py`](../../scripts/training/train_flights.py) calls `fit_baseline`
   for local training and exports the fitted predictor's matching configuration.
5. [`train_candidates.py`](../../scripts/training/train_candidates.py) admits only
   `frozen-logistic-cv` and the frozen active profile. It calls the same fit helper
   inside each chronological fold and for the final refit. Its dummy is diagnostic.
6. [Delivery](../../.github/workflows/2_delivery.yml) invokes
   `scripts.training.delivery` and the shared configurable training engine, not
   the legacy trainer. It includes every source unless the selected JSON lists
   it in `drop_sources`, and packages the exact winning predictor/configuration.
   Staging and production promotion serve that admitted artifact.

Changing the production JSON, helper constants or training policy is a reviewed
recipe revision, not a research experiment. The runtime configuration fingerprint
binds the saved configuration to a model but does not prevent someone editing
source. Existing models cannot be converted merely by editing JSON.

## Were PCA and LDA tested?

- **Five-seed feature-performance study:** no PCA or LDA candidates. It compared
  date/clock/scaler representations with fixed logistic regression and no projection.
- **Earlier comparison helper (now retired):** supported PCA 95% variance, PCA two components
  and LDA up to two components. Its projections affect numeric coordinates only;
  one-hot categories remain separate. Earlier results are not this five-seed study.
- **Freeze regression tests:** exercised numeric-only PCA/LDA on synthetic data,
  including train-only fitting, serialization and API compatibility.
- **New research runner:** supports both numeric-only and full encoded-matrix
  PCA/LDA. Synthetic tests fit every supported classifier without projection,
  with PCA and with LDA. This establishes implementation behavior, **not flight
  predictive performance or a new winning model**.

The [feature-only notebook](11_FEATURE_ONLY_NOTEBOOK.md) now performs descriptive
training-only diagnostics; encoding/scaler/PCA/LDA/model evaluation belongs to
this configurable engine. Historical helper results are not automatically rerun.

## Files to edit for research

- [`all_models.json`](../../configs/training/all_models.json): all 14 supported
  classifier entries, categorical date/clock plus robust scaling, five representation
  choices, five seeds. It requests **70 candidates, 350 seed/candidate runs,
  1,750 fold fits and one optional aggregate-winner refit**.
- [`logistic_feature_grid.json`](../../configs/training/logistic_feature_grid.json):
  the 36 date/clock/scaler combinations, five seeds, no projection or model export:
  **180 seed/candidate runs and 900 fold fits**. It mirrors the study's factors,
  but is a new runner, not a claim of reproducing its saved scores bit-for-bit.
- [`schema.json`](../../configs/training/schema.json): structural validation,
  supplemented by semantic checks and estimator parameter validation.

Copy an example to a task-specific JSON file in `configs/training/`, then edit:

```json
{
  "version": 1,
  "models": [
    {"name": "svm", "parameters": {"C": 2.0, "kernel": "rbf", "probability": false}},
    {"name": "forest", "parameters": {"n_estimators": 100, "max_depth": 12}}
  ],
  "features": {
    "date_encodings": ["categorical", "cyclic"],
    "clock_encodings": ["categorical", "cyclic"],
    "numeric_scalers": ["standard", "robust"],
    "drop_sources": ["CRS_ARR_TIME"]
  },
  "representations": [
    {"kind": "none", "scope": "numeric"},
    {"kind": "pca", "scope": "all", "components": 0.95},
    {"kind": "lda", "scope": "numeric", "components": 2}
  ],
  "validation": {
    "period": "2022_only", "folds": 5,
    "seeds": [42, 43, 44, 45, 46], "max_per_split": 10000
  },
  "resources": {"max_dense_bytes": 268435456, "max_runs": 240},
  "export_models": false
}
```

The lists form a Cartesian product: this example requests 48 configurations,
240 seed/candidate runs and 1,200 fold fits. Nothing changes the deployment
configuration. Use separate files for different parameter sets of the same
model; model names must be unique within a file.

### Seeds and optional search configuration (Stages 2–3)

[`unified_training.json`](../../configs/training/unified_training.json) is a
working **nested-search example**, not a deployment job. It demonstrates a
subset of models and per-model grids. The shared
[`training.py`](../../laia_flights/training/__init__.py) engine executes inner chronological
selection on each outer training partition. Disabling search evaluates fixed
parameters on the same outer future-date folds.

Use either `validation.seeds: [42,43,44,45,46]` or the pair `seed_count: 5`,
`base_seed: 42`. Counts such as 10/20 expand consecutive sampling seeds and remain
subject to `resources.max_runs`; both forms together are invalid.
`classifier_seed` is fixed across validation samples (default 42).
`final_refit_seed` explicitly controls the single winner's final development
reservoir sample and classifier seed (default 42). Final hyperparameter search
keeps `classifier_seed` fixed before that one refit. Sampling seeds
do not change classifier randomness and are not hyperparameters or a best-seed
selection mechanism. No ensemble is created.

For every model, `search: {"enabled": false, "param_grid": {}}` means fixed
parameters. For a grid, use `enabled: true` with arrays of values under estimator
parameter names, for example `{"C": [0.1,1.0,10.0]}`. An empty enabled grid is the
single fixed-parameter candidate. All families use the same grid declaration;
model lists select any subset, and `all_models.json` explicitly enumerates all.
`random_state` cannot be searched or conflict with `classifier_seed`.
`inner_folds` defaults to 3 for chronological tuning. Enabled search requires
explicit `resources.max_fits`. Dry-run reports outer/inner fits, the upper bound
for winner re-search/refit and `search_execution_available: true`. The shipped
example has exports disabled: **100 outer + 825 inner = 925 planned fit attempts**.
For the algorithm, budgets, selection thresholds and MLflow lineage, see the
[shared training guide](../model-development/0_CONFIGURABLE_TRAINING.md).

### Feature and projection choices

- Dates: `numeric`, `categorical`, `cyclic`, `cyclic_trend` (cycles plus ordinal
  days since 2022-01-01, **not epoch time**).
- Clocks: `numeric` hour/minute, `categorical` hour/minute, or `cyclic` minute-of-day.
- Numeric scaling: `standard`, `robust`, `maxabs`, `none`. One-hot indicators remain
  unscaled before any projection.
- `drop_sources`: exclude any predictor group, including `CRS_ARR_TIME` for
  scheduled destination-local arrival; never use actual arrival.
- `drop_sources`: explicit raw-source exclusions for ablations.
- Projection `kind`: `none`, `pca`, `lda`.
- Projection `scope`: `numeric` projects numeric coordinates and appends the
  untouched one-hot branch; `all` projects the entire encoded matrix, including
  one-hot columns. `none` uses `scope: numeric` as the no-projection convention.
- PCA `components`: an integer count or a fraction in `(0,1)` for retained
  training variance; omitted means 0.95. Full SVD is used.
- LDA `components`: one or two; omitted means up to two. Actual output can be
  smaller because of available feature/class rank. LDA is fitted using training
  labels only; it is not a label-free transform.

Unlike the historical numeric-only comparison helper, the new runner permits
robust or MaxAbs scaling before PCA/LDA explicitly. This is a separately declared
experimental choice, not an unnoticed change to the old helper.

With the categorical/robust baseline, numeric-only projection operates on only
duration and distance. It cannot reveal calendar/airport interactions. Full-matrix
PCA/LDA explores a different space and can be much more expensive.

### Classifier names and meanings

| Name | Implementation / important distinction |
| --- | --- |
| `logistic` | Scikit-learn logistic regression |
| `mdc` | Euclidean minimum-distance-to-class-centroid classifier, equal class treatment |
| `mahalanobis` | Minimum distance to class centroids using pooled **within-class** covariance with Ledoit–Wolf shrinkage, equal class treatment |
| `lda` | Gaussian linear discriminant classifier, default SVD solver |
| `fisher_lda` | Equal-prior Fisher/LDA projection followed by Euclidean nearest centroid in discriminant space; `n_components` 1 or 2, configurable `tol`; no probabilities |
| `gaussian_nb` | Gaussian Naive Bayes |
| `qda` | Gaussian Bayes with class-specific covariance: quadratic discriminant analysis |
| `knn` | K-nearest neighbors |
| `svm` | Scikit-learn SVC; default RBF and probability estimation disabled |
| `tree` | Decision tree |
| `forest` | Random forest |
| `adaboost` | AdaBoost classifier |
| `xgboost` | XGBoost classifier, default CPU histogram algorithm |
| `lightgbm` | LightGBM classifier, CPU-only device, one thread by default |

These names define the initial mathematical conventions. Mahalanobis here is
**not** class-specific-covariance QDA and has no prior-weighted discriminant.
Fisher LDA as a classifier is distinct from LDA as a preprocessing step: both
can be configured separately, including deliberately redundant combinations.
**Historical compatibility:** before Stage 2, the name `fisher_lda` meant sklearn's
Gaussian LDA classifier. Existing saved estimators are not rewritten, but rerunning
an old configuration with that name now means the approved distinct Fisher rule.
Use `lda` to reproduce the old classifier meaning. This explicit semantic revision
does not establish comparable flight-quality scores without rerunning.

`parameters` uses supported estimator parameter names, merged with the defaults
in [`research_models.py`](../../laia_flights/models/registry.py). Unknown names
are rejected. Configured values are subject to estimator fit-time validation.
Nested estimator objects are not constructed from JSON. Effective classifier
parameters are included in exported-model reports. Model random states default
to the validated fixed `classifier_seed`; deterministic classifiers have no
random-state setting. Legacy model-specific non-42 `random_state` settings must
move to `validation.classifier_seed` and agree across models.

## Gaussian assumptions and feature correlation

The runner logs diagnostics **only on each fold's training data**, separately
within each class, on raw numeric features and the continuous coordinates
actually supplied to the classifier after scaling/projection:

- D'Agostino–Pearson marginal normality statistic, p-value and BH-adjusted q-value.
- Within-class Pearson correlations.
- Explicit constant/insufficient-support status; normality requires at least
  20 observations per class, with at most 5,000 observations per class inspected.
- One-hot categorical columns are excluded from Gaussian diagnostics and their
  count is recorded. Full-matrix projections produce continuous coordinates that
  are diagnosed rather than treated as the original binary columns.

**Failure to reject normality does not prove a Gaussian distribution.**
Marginal Gaussianity does not prove joint multivariate Gaussianity. With large
samples, very small deviations may be statistically significant; with small
samples, tests have weak power. Inspect distribution plots and effect sizes in
the actual data study as well. Numeric date components and bounded cyclic values
also need not be Gaussian.

Gaussian NB assumes feature independence **conditional on the class**. Zero
Pearson correlation alone does not prove independence. QDA does not assume
independence: it models class-specific covariance, but needs adequate support,
stable covariance and an approximately Gaussian class-conditional joint shape.
Gaussian `lda` assumes a common class covariance. Fisher projection maximizes
class separation before the separately defined equal-prior centroid decision.

PCA components are globally uncorrelated in the training data, not necessarily
uncorrelated within each class or independent. LDA projections do not guarantee
Gaussianity either. One-hot columns have deterministic dependencies and cannot
all be modeled as nondegenerate Gaussian continuous measurements. Full covariance
models may fail on such matrices; the example QDA's `reg_param=0.1` is an explicit
research regularization choice, **not a guarantee of validity**.

Diagnostics do not automatically accept/reject Gaussian models. Compare their
chronological validation performance and record assumption limitations. Rank/
convergence warnings during fitting are recorded as failed runs, not quietly
ignored or replaced with another model.

## Execution, safety and results

All model dependencies are pinned in shared
[`requirements.txt`](../../requirements.txt), including LightGBM 4.6.0 and
CPU XGBoost 3.1.2 (Linux CPU-only wheel). Configuration validation additionally uses
[`requirements-experiments.txt`](../../requirements-experiments.txt).
Both boosting adapters preserve string labels and class-probability order.
LightGBM inference uses its fitted booster on the unnamed encoded matrix, avoiding
upstream sklearn feature-name warnings without suppressing warnings.
Container/VM native-library provisioning (notably `libgomp`) and all-model Delivery
admission remain Stage 6 work: Python dependency availability alone is not verified
container deployment readiness.

```bash
# Use your chosen project environment and package manager:
.laia-venv/bin/python -m pip install -r requirements-experiments.txt
# For a uv-created environment without pip:
uv pip install --python .laia-venv/bin/python -r requirements-experiments.txt

# Validate/count the matrix without reading flight data or fitting models:
.laia-venv/bin/python -m scripts.training.run_experiments \
  --experiment configs/training/all_models.json --dry-run

# Run only when you deliberately authorize this research workload:
.laia-venv/bin/python -m scripts.training.run_experiments \
  --experiment configs/training/all_models.json \
  --data /absolute/path/to/development.csv \
  --output artifacts/research-new-run
```

- Default examples select within 2022 only. `pooled_development` explicitly
  includes January–September 2023 in chronological selection. Both skip Q4
  before label/eligibility inspection. Never treat previously opened Q4 as pristine.
- All models share the same whole-date folds and common valid-arrival sampling
  population per seed, even when arrival is not a predictor.
- Every learned vocabulary, scaler, projection, covariance and classifier is
  fitted from the fold's training rows only.
- `max_runs` bounds the declared matrix. `max_dense_bytes` rejects dense
  conversion/projection/covariance shapes before allocation. It covers the matrix
  plus a covariance-sized array, **not total process peak memory or SVD workspace**.
  Start small; full one-hot covariance/SVD can be expensive.
- The runner saves experiment/input/source hashes, per-seed/per-candidate fold
  metrics, supports, confusion matrices, diagnostics, timing and explicit failures,
  plus `summary.json` and `ranking.csv`.
- Ranking uses unweighted fold-mean macro-F1, then averages across sampling seeds.
  Only configurations completing **all configured seeds/folds** enter the ranking.
  Seed SD is descriptive, not a confidence interval.
- With `export_models: true`, the runner re-searches the aggregate winner's grid
  on the declared final development sample, then fits **one** model at
  `selected/`. It does not copy any highest-scoring seed artifact or score the
  final model on its own training rows. Earlier per-seed export behavior was
  deliberately superseded in Stage 3; historical artifacts are not rewritten.
- MDC, Mahalanobis, Fisher LDA and default SVM do not provide class probabilities. Their
  classification metrics remain available, while log-loss/AUC/AP are `null` with
  explicit capability status. Distances/margins are not fabricated probabilities.
  `svm.parameters.probability=true` enables SVC's training-internal probability
  fitting; it is not chronological calibration or a guarantee of calibration.
- Partial failures remain visible and cause CLI exit code 1. No successful-seed-only
  average is reported for a configuration that failed another seed.
- Unknown config/settings, unavailable optional dependencies and invalid data
  stop execution explicitly. Existing output directories are never overwritten.
- By default no MLflow writes occur. Explicit `--track` logs seed/outer/inner
  lineage and registers just the selected winner; it does not approve a Staging
  alias, mutate the main feature JSON or deploy. All families are locally
  trainable and serializable; they are
  not selected automatically by a shipped config.

Fold-local raw-source selection is an explicit per-configuration switch,
`feature_selection.enabled` (mandatory), plus `policy_path` when enabled. See the [training guide](../model-development/0_CONFIGURABLE_TRAINING.md)
for the versioned notebook artifact, family-specific scores, inner-fold
top-1…top-8 search, strict all-source compatibility and expanded fit/association
budgets. The original unselected procedure remains alongside each selector
counterpart, and Q4 remains excluded from source ranking and tuning.

This implementation is locally validated with synthetic fixtures. No new
real-flight model-quality study is established by adding this runner.

## Local validation record — 7 November 2026

The following 589-test record describes the earlier research implementation;
Stage 2 validation is recorded separately in the reorganization plan and interaction
log. It is not a claim that the new nested search engine already exists.

- 58 research tests passed, including all classifiers on raw/PCA/LDA
  inputs and a complete 60-candidate/five-fold synthetic matrix with both scopes.
- Full Python 3.10 suite: 589 passed, five opt-in tests skipped.
- Separate actual temporary MLflow artifact/registration/Staging-alias roundtrip
  passed, confirming compatibility of the unchanged frozen deployment path.
- Whole-repository Ruff, mypy (38 source files), feature/experiment JSON schema,
  pinned actionlint/ShellCheck and research dependency consistency passed.
- Both shipped dry-runs returned the exact fit counts documented above.

These are local software checks, not measurements of real-flight quality or
proof of VM/GitHub deployment. Synthetic covariance-model fixtures use continuous,
noncollinear inputs; they do not validate Gaussian assumptions for real one-hot
flight feature matrices.
