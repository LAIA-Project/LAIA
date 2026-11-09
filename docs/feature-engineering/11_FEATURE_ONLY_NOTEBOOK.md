# Feature-only notebook and training handoff

Requester **jnmonsanto**, Stage 5 approved 8 November 2026. This is a local
software/documentation change, not a new real BTS experiment or deployment.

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
- Evidence JSON/CSV/PNG exports, an automatic versioned feature-selection policy
  artifact with exploratory rankings/provenance, and an optional manually
  reviewed raw shortlist.

It does **not** fit a classifier, scaler, PCA or LDA; compute univariate model AUC;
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

The default route requires a manifest containing all 24 months but opens only the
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
| `LAIA_NOTEBOOK_SEED` | Prespecified reservoir/display seed, default 42 |
| `LAIA_NOTEBOOK_OUTPUT_DIR` | Optional fresh output directory; existing directory fails rather than overwriting evidence |

Without a named output directory, execution creates an ignored
`artifacts/feature-evidence-<UTC timestamp>/`. Keep source outputs empty. Execution
does not modify the notebook, runtime JSON or any model.

Outputs include `feature-evidence.json`, `training-feature-summary.csv`,
`training-associations.csv`, `training-spearman-correlation.csv`,
`training-subgroups-<field>.csv` and figures. Evidence records exact diagnostic
configuration/base hashes, source/input SHA-256, sample/seed/scope, population
counts, training date/class support, association/subgroup results and limitations.
Input identities in local artifacts can be machine-specific absolute paths;
shared documentation remains repository-relative. No raw flight rows exported.
The notebook also writes `feature-selection-policy.json` automatically. It
contains the versioned η²H/Cramér's-V scoring policy, configuration/input/source
provenance and exploratory rankings/subsets for all twelve date/clock recipes.
It is a policy/provenance artifact, not an automatic feature choice.

Default review state is **unreviewed**. To export
`reviewed-feature-shortlist.json`, fill `REVIEWER` and `FEATURE_DECISIONS` in the
last code cell. Every cleared raw source needs `consider` or `exclude` plus a
nonempty evidence-based rationale. `consider` means a candidate for controlled
evaluation, not proven best. The shortlist links the evidence/config hashes.
It is intentionally **not a model configuration or automatic import into training**.

## What to configure outside the notebook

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
