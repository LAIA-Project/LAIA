# Feature notebook and local training handoff

> Current local training: [compact encoding/imbalance search](../model-development/COMPACT_SEARCH.md),
> with 975 base fits/1,625 maximum attempts and five final seeds.
> Read the [complete development history, periods and commands](../planning/PROJECT_LIFECYCLE.md)
> for top-k, staged, temporal and later branch-specific operational work.

## Current notebook contract — audited 11 December 2026

The filename retains its feature-analysis origin; the current notebook is
**not entirely feature-only**:

- Descriptive cells sample 2022 only: missingness, distributions, associations,
  encoding boundaries and temporal/airline/origin support. Bounded PCA/LDA
  diagnostics fit training-only projections, never compact predictor inputs.
- Final cells invoke `scripts.training.local_finalists.export_finalists`:
  configured 2022 feature/encoding/policy search, final training and natural
  January-September 2023 validation. Compact is the default; temporal-large
  and fixed-categorical are explicit alternatives. No local Q4 or MLflow.
- Default inputs verify the **21-month development DVC output**, opening only
  its twelve 2022 archives for descriptive exploration. Explicit
  `LAIA_NOTEBOOK_INPUTS` is a non-DVC override; provide all development months
  for the complete predictive workflow. No automatic pull.
- `LAIA_NOTEBOOK_SAMPLE_LIMIT` controls the descriptive reservoir;
  the first configured `validation.seeds` value controls its seed, **not**
  the obsolete `LAIA_NOTEBOOK_SEED` environment variable. Predictive caps,
  windows and seeds come from the chosen experiment.
- `LAIA_NOTEBOOK_EXPERIMENT` selects the JSON;
  `LAIA_NOTEBOOK_OUTPUT_DIR` selects a fresh output. For verified continuation,
  reuse the exact run identity with `LAIA_NOTEBOOK_RESUME=1`. Keep all journal
  companions and selected-only/full-export evidence.
- The old manual shortlist/top-k policy export is absent. Descriptive tests
  do not eliminate current search candidates.

Use the [local run guide](../planning/PROJECT_LIFECYCLE.md#5-run-local-search--final-training--validation)
and [current usage](../usage/2_FEATURES_AND_TRAINING.md), rather than applying
the historical Stage 5 restrictions below to today's final training cells.

## Historical Stage 5 record — 8 November 2026

The following responsibility/acceptance sections describe the feature-only
refactor requested by **jnmonsanto** at that date. Present-tense statements
inside this historical record do not override the current contract above.

## Responsibility boundary

[`01_flight_feature_analysis.ipynb`](../../notebooks/01_flight_feature_analysis.ipynb)
now answers **which legal raw predictors deserve controlled evaluation**, not
which classifier/encoding/scaler wins. Its filename now reflects this descriptive,
feature-only responsibility; it does not train a baseline model.

It includes:

- Current input availability/leakage metadata, full exclusive population counts
  and overlapping per-field missing/invalid counters.
- A prespecified training-only reservoir, class counts and sample provenance.
- Distributions of all cleared inputs/calendar/local-clock components; numeric
  violins and nominal category proportions without arbitrary airport ID numbers.
- Kruskal–Wallis H/eta-squared and chi-square/Cramer's V with BH q-values, constant
  status and sparse expected-cell diagnostics.
- Numeric Spearman correlations, including undefined constant correlations.
- Training monthly/carrier/origin observed class proportions with support.
- Descriptive evidence JSON/CSV/PNG exports. Model feature selection belongs to
  the staged pipeline; the notebook does not export top-k rankings or a raw shortlist.

The descriptive study does **not** fit a classifier, scaler, PCA or LDA; compute univariate model AUC;
run feature/scaler/model tournaments, hyperparameter grids or predictive
validation; register an MLflow model or change any deployed configuration.
Distributions are assumption diagnostics, not a Gaussian test for every classifier.

Associations do not prove causality, practical predictive improvement or universal
feature importance. Same-day/route dependence and rare categories limit
independence-based tests; q-values do not repair those assumptions. The notebook
never applies an automatic p-value/effect-size cutoff.

## Data and time semantics

The eight cleared sources are `FL_DATE`, `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST`,
`CRS_DEP_TIME`, `CRS_ARR_TIME`, `CRS_ELAPSED_TIME`, `DISTANCE`. The notebook uses
their common complete-input population; missing arrival clocks may exclude rows
even when a later deployment profile does not require arrival. Missingness is
reported **among eligible training flights before predictor exclusion**. Multiple
field counters can overlap for one flight and must not be added as population
exclusions. Completed-flight labels remain `<15`, `15–<60`, `≥60` minutes.

The historical default required a manifest containing all 24 months but opened only the
12 configured 2022 training archives. It does not download anything. An explicit
input subset may include other dates for boundary testing: validation rows are
withheld before eligibility/label construction; Q4 rows remain protected in the
same manner. Historically inspected Q4 remains non-pristine.

[`development_sample`](../../laia_flights/data/__init__.py) now accepts
`included_splits=('train',)` and `audit_fields=True` for this notebook. Its default
train/validation behavior and independent reservoir seeds are unchanged for
existing training callers. The sample cap bounds retained rows, **not scan time**.
The sample lacks a unique scheduled-flight key: no population duplication claim
is made.

Calendar components and hour/minute are **diagnostic coordinates**, not a
recommended learned representation. Departure stays origin-local and arrival
destination-local. HHMM is decomposed correctly; duration is the published
scheduled duration, never a difference between local airport clocks. Epoch
conversion requires unavailable timezone/DST/rollover metadata. Constant year
remains visible in diagnostics even though the configurable encoding recipe
omits it for 2022-only selection.

## Run and review

Use Python 3.10 with [`requirements-flight-dev.txt`](../../requirements-flight-dev.txt),
from the repository root or notebook directory. Explicit controls:

| Setting | Meaning |
| --- | --- |
| `LAIA_NOTEBOOK_INPUTS` | Optional nonempty JSON array of input paths; explicitly labeled subset, no silent manifest fallback |
| `LAIA_NOTEBOOK_SAMPLE_LIMIT` | Positive maximum retained training rows, default 2,000 |
| `LAIA_NOTEBOOK_SEED` | Historical reservoir/display seed control; current seed comes from experiment JSON |
| `LAIA_NOTEBOOK_OUTPUT_DIR` | Optional fresh output directory; existing directory fails rather than overwriting evidence |

Without a named output directory, execution creates an ignored
`artifacts/feature-evidence-<UTC timestamp>/`. Existing saved outputs are historical evidence. Execution
does not modify the notebook, runtime JSON or any model.

Outputs include `feature-evidence.json`, `training-feature-summary.csv`,
`training-associations.csv`, `training-spearman-correlation.csv`,
`training-subgroups-<field>.csv` and figures. Evidence records exact diagnostic
configuration/base hashes, source/input SHA-256, sample/seed/scope, population
counts, training date/class support, association/subgroup results and limitations.
Input identities in local artifacts can be machine-specific absolute paths;
shared documentation remains repository-relative. No raw flight rows exported.
The obsolete top-k policy export and manual raw shortlist have been removed.
The evidence does not filter staged feature candidates.

## Historical configuration notes (superseded by the staged search guide)

Use explicit files in [`configs/training/`](../../configs/training/) and the
[shared training guide](../model-development/0_CONFIGURABLE_TRAINING.md):

- `features.drop_sources` to exclude predictor groups, including scheduled
  arrival (`CRS_ARR_TIME`); use separate files for matched ablations.
- `features.drop_sources` for a specific reviewed whole-group ablation. Compare
  separate configuration files for different drop-source sets; do not combine
  independent drop gains without evaluating the combined recipe.
- Date/clock encoding and numeric scaler lists.
- `representations` for numeric/all PCA or LDA.
- `models`, fixed parameters/optional grids and declared sampling/classifier/final
  seeds.
- Optional `feature_selection.policy_path` to pin a reviewed compatible notebook
  artifact; include all eight legal sources and budget
  `resources.max_feature_selection_tests`. Each existing recipe is retained and
  gains a top-1…top-8 selector counterpart. Scores are recomputed on inner and
  outer training rows and again for the development refit; Q4 is never used for
  this scoring. `drop_sources` is incompatible with selection.

The engine uses complete chronological procedures, aggregate macro-F1 and
explicit optional quality minima, then one exact winner/refit. Predictive
precision/recall/confusion matrices and subgroup metrics belong there, not in a
descriptive feature notebook. No project threshold is invented by this notebook.
Actual VM capacity and real-data study execution still require separate approval.
Stage 6 selectable Delivery integration is not part of Stage 5.

Stage6 has subsequently been approved and connected to the shared engine; see
[configurable Delivery](../cicd/7_CONFIGURABLE_DELIVERY.md). The notebook remains
feature-only and does not trigger automated selection or deployment.

## Retired duplication and retained compatibility

- Removed fixed 36-recipe specification/rank/compare/ablation engine from
  `features/study.py`; retained the deterministic recipe builder used by
  configurable training. Moved association/FDR/cycle helpers into that feature
  context. Batched extraction now lives beside the serving extractor.
- Removed hardcoded profile/model tournaments and logistic univariate AUC.
- Removed unused ROC/projection plotting helpers; retained descriptive plots.
- Removed four temporary flat notebook exports: `laia_flights/eda_plots.py`,
  `laia_flights/feature_study.py`, `laia_flights/evaluation.py`,
  `scripts/download_bts.py`.
- Narrowed four durable legacy modules to fitted classes only. Existing trusted
  serialized model paths still load; artifacts are not rewritten.
- Retained `FeatureRepresentation` learned-state behavior. A dedicated
  `fit_frozen_baseline` preserves the exact robust/logistic/seed42/max_iter1500
  frozen fit and configuration export until Stage 6 changes Delivery.

Historical feature reports and original evidence remain unchanged; their prior
helper paths/commands are not current entry points.

## Verified local acceptance

Final Python 3.10 suite: **663 passed, 6 opt-in skipped in 166.82s**.
Separately, both actual temporary localhost MLflow integration tests passed
(61.35s), verifying shared winner registration and unchanged frozen
artifact/Staging behavior. No shared/external MLflow instance was used.
Ruff, mypy (49 configured source files), feature/training schemas, editor
diagnostics and scoped whitespace checks passed. Shared dry-run remains925 fits.

The synthetic notebook smoke executed all code cells in a temporary explicit
Python kernel with classifier/PCA/LDA fitting tripwires and future-label
tripwires. It verified144 eligible sampled rows, eight raw sources,12 monthly
groups,15 figures, required CSV/JSON exports and output-free source identity.
Five review-branch tests additionally verified exact shortlist/evidence hashes
and explicit failures for missing reviewer/source/decision/rationale.
No real BTS notebook run or new best-feature/model claim occurred.

### Notebook feature study update — 2026-12-06

The notebook now defaults to `configs/training/ablations/staged.json`. Its descriptive study retains distributions/violin plots, Kruskal–Wallis H tests, Cramér’s V, Spearman correlation, encoding diagnostics and temporal/subgroup analysis for raw and derived features. The obsolete top-k scoring/policy export and manual raw-feature shortlist interface have been removed. These statistics do not filter the staged search. Legacy selection-policy code/configuration remains for compatibility with earlier experiments. Full staged execution retains five final seeds for XGBoost, LightGBM and random forest and exports one validation-selected artifact per family.

## Compact study introduced — 6 December 2026

The notebook now defaults to `configs/training/compact.json` and `search_protocol: "compact"`. It keeps all predictor quantities, omits year/PCA/LDA from predictors and compares48 grouped encoding recipes ×three training imbalance policies on two fixed2022 chronological windows. The top2 encoding/policy pairs per family get eight regularization settings, followed by five final seed refits per selected family. CPU cap975fits(864screen+96grid+15final),495candidate/fidelity evaluations,15natural2023validation inference evaluations. Search fits up to10kactualtraining rows/window; final cap50k(49998ifexactthreeclassbalance). Allfive runs and per-class reports/counts are retained; only one validation-selected artifact per family goes into the verifiedthree-candidate VM bundle. A compact BTS experiment has now completed; no VM transfer has occurred (see completed results below).

Natural/weighted training shares rows; weights use only training labels. Balanced class reservoirs draw unique eligible flights within each training window; holdouts and2023 stay natural. PCA/LDA remain exploratory training-only notebook diagnostics. Cache/resume/source-identity/parent-only journal and bounded CPU/GPU retry controls remain active; autoGPU mode needs an explicit1625fit allowance. Historical baseline/exhaustive/staged sections below or above retain their original scope; they are not current notebook defaults. [Current protocol, precise windows/grids and limitations](../model-development/COMPACT_SEARCH.md).

## Completed compact run — 6 December 2026

The full local experiment completed: 975 classifier fits, 15 final validation evaluations, 27min46s journal elapsed; 15 local model artifacts and three selected-only VM candidates verified. Five-seed mean macro-F1 changed RF0.339887→0.370414 / XGB0.336346→0.379397 / LGB0.337046→0.374122. Mean severe recall changed 4.03%→49.22% / 3.58%→40.66% / 3.71%→39.07%, respectively. Selected seeds are RF43/ XGB42/ LGB42. The same natural 10k 2023 validation sampling provenance/support is verified; multiple training interventions changed together, so this is not isolated causal evidence. Severe precision remains ~12%, with many false alerts and lower overall accuracy. No new in-sample training evaluation or calibrated operating point was established. [Measured results, per-seed scores, hashes, runtime scope and limitations](../model-development/experiments/2026-12-06-compact/REPORT.md). No VM transfer, Q4 evaluation or MLflow publication was performed. Earlier pending-run statements record implementation/proposal time and are superseded by this observed completion.
