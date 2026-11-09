# Frozen flight-delay baseline configuration

> **Arrival-default correction, 8 November 2026:** the current `categorical_robust`
> source profile and shipped training configurations include scheduled arrival.
> `drop_sources: []` retains all eight legal source groups; an explicit
> `drop_sources: ["CRS_ARR_TIME"]` removes arrival. The seven-field recipe below
> is historical evidence, not the current default. Existing fitted artifacts keep
> their embedded configuration; changing source does not update production.
>
> **Stage6 update, 8 November2026:** the local frozen baseline remains available,
> but [configurable Delivery](../cicd/7_CONFIGURABLE_DELIVERY.md) now uses an
> explicitly selected training JSON and its aggregate winner. The original
> automated freeze below is historical policy, not a restriction on new Delivery.

Decision: **jnmonsanto, 7 November 2026**. Scope: the default local baseline,
automated Delivery training, MLflow registration and the exact artifact served
by Staging and later production promotion.

The selected recipe is **categorical date / categorical clock / robust numeric
scaling**, named `categorical_robust` in
[`flight_features.json`](../../configs/flight_features.json). This is an explicit
baseline choice, not a claim that feature engineering is complete or that the
model meets a minimum predictive-quality target.

## Evidence and decision

The [five-seed study](8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md) compared 36
date/clock/scaler combinations on five chronological folds within 2022, with a
10,000-row cap and reservoir seeds 42–46. This recipe had the highest aggregate
macro-F1, **0.318135**, but won only two seeds and led second place by **0.000079**.
Its average severe-delay recall was **1.16%**.

The requester chose to freeze the aggregate leader despite that instability.
Scheduled arrival is excluded: the separate arrival ablations improved the mean
but did not establish this exact fixed arrival-inclusive recipe. No new BTS run
or deployment is established by this document.

The study report preserves its historical "no recipe freeze" conclusion. This
later explicit decision supersedes that operational status, not the evidence or
its limitations. Q4 2023 was previously opened elsewhere and must not be used to
revise this recipe or described as a pristine holdout.

## Exact predictors and transformations

| Raw source | Logical feature(s) | Transformation |
| --- | --- | --- |
| `OP_UNIQUE_CARRIER` | `carrier` | One-hot operating airline |
| `ORIGIN` | `origin` | One-hot origin airport |
| `DEST` | `destination` | One-hot destination airport |
| `FL_DATE` | `month`, `day_of_month`, `day_of_week` | One-hot calendar component categories |
| `CRS_DEP_TIME` | `departure_hour`, `departure_minute` | One-hot origin-local scheduled clock components |
| `CRS_ELAPSED_TIME` | `scheduled_duration` | Numeric minutes, robust-scaled |
| `DISTANCE` | `distance` | Numeric miles, robust-scaled |

There are **seven raw fields, eight categorical logical features and two numeric
logical features**. One-hot expansion produces a training-vocabulary-dependent
number of model columns.

- Calendar month/day/weekday values are converted to categorical strings, not
  month/weekday names. Weekdays use Monday=1 through Sunday=7.
- Integral HHMM is parsed into hour 0–23 and minute 0–59, then represented as
  categories. It is not treated as a decimal value or converted to UTC/epoch.
- There is no year, ordinal trend, sin/cos encoding, arrival clock, interaction
  expansion, feature screening, PCA or LDA in the frozen baseline.
- `ARR_DELAY` supplies the three-class target: `<15` on time, `15–<60` moderate,
  `>=60` severe. `CANCELLED`/`DIVERTED` determine eligibility, never predictors.
- Actual operations, delay causes and unverified aircraft assignment are excluded.

## Learned preprocessing and classifier

[`fit_baseline`](../../laia_flights/models/predictor.py) routes this profile through the
existing [`fit_experiment`](../../laia_flights/training/representations.py) helper:

1. Deterministic raw-record validation and extraction.
2. A separate numeric branch using `RobustScaler`: training median centering and
   interquartile-range scaling, `quantile_range=(25, 75)`, `unit_variance=False`.
3. A categorical `DictVectorizer` one-hot branch; indicators are **not scaled**.
   Unseen categories do not add columns or refit the vocabulary.
4. Sparse concatenation, followed by CPU scikit-learn logistic regression.

Classifier settings are `max_iter=1500`, `random_state=42`, with pinned
scikit-learn 1.7.2 defaults: `solver='lbfgs'`, `penalty='l2'`, `C=1.0`,
`tol=0.0001`, `class_weight=None`, `fit_intercept=True`. There is no class
reweighting, threshold tuning or hyperparameter search. Predictions use the
classifier's normal class decision. A convergence warning invalidates a frozen
fit rather than silently publishing a partially optimized model.

Vocabulary, median/IQR and coefficients are fitted from each training fold only.
The serialized `FlightPredictor` carries both deterministic configuration and
learned preprocessing/model state. Editing JSON cannot convert an old fitted
model; retraining is required.

## Local training versus automated Delivery

### Local baseline command

```bash
.laia-venv/bin/python -m scripts.training.train_flights \
  --data /absolute/path/to/development.csv \
  --output artifacts/frozen-baseline-new-run
```

The default configuration selects `categorical_robust`. This local command fits
2022 sampled training rows and reports January–September 2023 validation; it does
not register or deploy a model. Its default sample cap is 10,000 per period.
Use a new output directory. Explicit alternative `--profile` options remain for
research and legacy reproduction, not automatic Delivery selection.

### Automated Delivery policy

[`train_candidates.py`](../../scripts/training/train_candidates.py) admits only policy
`frozen-logistic-cv`, five folds, and the frozen active profile. It trains **one
logistic recipe plus a diagnostic most-frequent dummy**, never an alternative
encoding winner. The dummy uses its legacy preprocessing and cannot be selected.

- Delivery fetches only January 2022–September 2023 archives, checks lineage and
  uses independent development reservoirs, capped at 50,000 rows per period,
  sampling seed 42.
- The common valid-input sampling population still requires valid scheduled
  arrival, preserving study comparability. Arrival is **not required by the
  frozen prediction API** and is not an estimator input.
- The automatic protocol pools both development samples and uses five expanding,
  whole-date folds over six chronological date blocks. Every fold must contain
  all three classes on both sides.
- Each fold fits preprocessing and the frozen classifier afresh. Report
  unweighted mean macro-F1, delay precision/recall/F0.5, severe precision/recall,
  accuracy, per-fold supports and confusion matrices, and descriptive fold SD.
- No minimum performance threshold or dummy-improvement gate is applied, retaining
  the latest accepted policy. Old `MODEL_MIN_*` and `MODEL_SELECTION_MODE`
  variables are not used. Authentication, data validity, convergence, artifact
  integrity and deployment checks remain mandatory.
- Refit the same recipe on all sampled development rows to produce the serving
  artifact; do not evaluate that refit on its own training rows.

This automatic pooled-development protocol and larger sample differ from the
2022-only five-seed study. **0.318135 is historical development evidence, not a
promised Delivery score or the performance of the eventual refitted artifact.**
Freezing the recipe opens the previously reserved development-reporting period
for this existing automatic protocol, not Q4.

## MLflow, packaging and deployment chain

1. Successful same-repository CI for a push to `develop` admits
   [Delivery](../../.github/workflows/2_delivery.yml) at the exact tested SHA.
2. Delivery records frozen profile, robust scaling, classifier parameters,
   configuration/code/input hashes, fold metrics and the serialized bundle in
   MLflow. Only the frozen logistic artifact receives a registered version.
3. Before packaging, Delivery checks the report identifies the frozen logistic
   profile and robust scaling. It packages the **exported matching configuration**,
   not an independently reconstructed recipe, with the exact model.
4. [Staging](../../.github/workflows/3_staging.yml) verifies source/image/model
   identity, checks the API and persistent rollout, then approves the matching
   MLflow version's `staging` alias. It does not retrain or choose another encoding.
5. Production promotion remains a separate reviewed `main` operation that deploys
   the admitted image/model, without retraining.

See the [MLflow integration guide](../cicd/6_MLFLOW_DEVELOP_INTEGRATION.md) for
required GitHub variables/secrets and operational acceptance checks.

**A local commit alone does not trigger this chain.** The task branch must be
pushed and reviewed in a PR targeting `develop`; an approving team-member review
and required checks precede merge. CI after the develop update then admits
Delivery. `workflow_run` definitions must also be available on the repository
default branch; older default-branch definitions can prevent the intended chain.
Do not bypass the branch/review policy to publish them.

Local tests are not evidence that VM credentials, runner connectivity, MLflow
storage, resource capacity or live Actions deployment succeed. No GPU is required.
The 4 CPU/4 GiB container cap and 90-minute job timeout remain bounds, not verified
real-data capacity guarantees.

## Regression coverage and future changes

Tests compare the frozen feature list exactly with the study's chosen recipe,
assert robust scaling in all five logistic folds and final refit, reject an
alternative Delivery profile/policy and nonconverged frozen fits, and verify
saved configuration/hash, trusted-fixture serialization and offline/API parity.
Existing research-profile tests explicitly select their historical profile.

Local validation on 7 November 2026: **531 tests passed, five opt-in tests
skipped** in the full Python 3.10 suite; the actual temporary MLflow roundtrip was
then enabled separately and **passed**, including model-bundle download,
registration and exact Staging alias approval. Whole-repository Ruff, mypy
(35 source files), feature JSON schema and pinned actionlint/ShellCheck passed.
No real BTS retraining, GitHub write or VM deployment was performed.

Any later change to inputs, encodings, scaler, classifier settings, decision
policy or eligibility requires an explicit reviewed revision, new validation and
retraining. Existing models retain their own fitted configuration; never relabel
them as this recipe merely by changing the active JSON profile.

For model/feature/PCA/LDA research without changing this deployment policy, use the
[configuration-driven experiment runner](10_CONFIGURATION_DRIVEN_EXPERIMENTS.md).
