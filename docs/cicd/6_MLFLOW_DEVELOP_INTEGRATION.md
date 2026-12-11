# MLflow integration for develop Delivery and Staging

> The [MLflow release comparison](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md#mlflow-and-dvc-across-releases) relates this early training-and-registration workflow to frozen Delivery and the local cascade workflow.

> **Superseding architecture, 8 December 2026:**
> [implemented CI/CD](2_CICD_SUMMARY.md) and
> [reviewed frozen-bundle admission](7_CONFIGURABLE_DELIVERY.md) describe the
> current workflow. `LAIA_FINALIST_MANIFEST` selects the embedded experiment;
> `LAIA_TRAINING_CONFIG` and VM refitting instructions below are historical.
> Delivery evaluates trusted frozen artifacts on DVC Q4, registers the exact
> winner and packages it by digest. Staging approval gates artifact publication;
> production alias update is best-effort after rollout/forwarding checks.
> Historical IPs and original claims below are not current configuration advice.

Requester: jnmonsanto. Local implementation on `codex/mlflow-actions`; no commit,
push, GitHub settings change, workflow dispatch or VM change performed.

## Frozen baseline update — 7 November 2026

> **Current Stage6 integration:** [configurable Delivery](7_CONFIGURABLE_DELIVERY.md)
> supersedes the fixed selection policy below. Set `LAIA_TRAINING_CONFIG` to a
> checked-out export-enabled training JSON; empty explicit minima are allowed,
> including below80% delay precision. Candidate/registry/Staging now additionally
> verify feature-config file bytes. Earlier sections retain dated provenance.
>
> **Current Q4 selection update — 8 November2026:** Delivery chooses the best
> development recipe per family, searches/refits all champions on development,
> then compares their frozen predictors on full eligible Q4 by default.
> `selection.q4_comparison.max_rows` optionally caps a shared sample; omitted
> means full Q4. Scores are explicitly selection/validation, not independent
> final testing. Only the exact Q4 winner is registered and pinned for Staging.
> This supersedes historical no-Q4-selection statements below; Q4 fitting or
> tuning features/grids/seeds/thresholds remains forbidden.

The requester subsequently froze **categorical/categorical/robust** for local
training, Delivery, MLflow and deployment. The active profile is now
`categorical_robust`; automatic training validates only this logistic recipe plus
a diagnostic dummy, rather than comparing four encodings. The fixed policy is
`frozen-logistic-cv`, five chronological folds, still with **no minimum performance
thresholds**. Every logistic fold and the final refit use robust numeric scaling
and unscaled one-hot categories. Delivery checks the selected report before
packaging its exact exported configuration. See the
[complete frozen configuration](../feature-engineering/9_FROZEN_BASELINE_CONFIGURATION.md).

The protocol below describes the earlier comparison mode; its four-candidate
selection steps are superseded by this freeze. Authentication, sampling/folds,
refit, bundle publication, Staging identity/alias approval and release restrictions
remain applicable.

## Earlier accepted selection protocol — 7 November 2026

The requester selected **five chronological folds**, logistic regression as the
model family, and **no minimum performance thresholds**: the best candidate wins.

1. Successful same-repository CI on a develop push admits Delivery, using its exact tested SHA.
2. Authenticate to `http://10.17.0.202/mlflow` from the runner and training container.
3. Sample development only: bounded independent reservoirs for 2022 and January–September2023,
   up to50,000 rows each. The Q4 2023 test period is skipped before outcome inspection.
4. Pool sampled development rows and sort unique flight dates. Partition dates into
   six near-equal blocks. Fold1 trains on block1 and validates on block2; fold2
   trains on blocks1–2 and validates on block3; continue through fold5. Entire dates
   remain together. Each side must contain all three classes or training fails.
5. Compare four logistic-regression candidates: numeric, textual, cyclical and
   cyclical-with-arrival, all approved features per profile, no feature screening
   or PCA. This compares encodings, not tree/forest models or a hyperparameter grid.
   The common valid-input population includes scheduled arrival clock, matching
   earlier cross-profile protocol; textual does not use arrival as a predictor.
6. Fit preprocessing, vocabularies/scalers and classifier separately inside each
   training fold. Score all candidates on identical validation folds. Rank by
   unweighted mean macro-F1; ties use mean delayed precision, severe recall, then
   name. Fold reports contain date boundaries, supports, confusion matrices and
   full metrics; MLflow logs means, population standard deviations and fold metrics.
7. A most-frequent dummy is diagnostic only. Neither beating it nor achieving any
   fixed score is required. The selected model family remains logistic regression.
8. Each configuration is also refitted on all sampled development rows for its
   serialized artifact, without evaluating that refit on those rows. Publish only
   the cross-validation winner's exact joblib/config/report bundle; serving uses
   that exact artifact. This is not an MLflow pyfunc flavor.
9. Staging verifies release/source/model/image identity, rolls out and checks the
   service, then moves the matching MLflow version's `staging` alias. Registry
   client cleanup must pass before publishing the validated release.

No fold model is selected merely for a lucky high score. No final test score is
used to choose candidates, gates or hyperparameters. This automatic workflow does
not re-open the already inspected Q4 holdout; a separate final test assessment is
reporting only, and cannot provide a pristine unseen estimate after prior access.

Authentication, valid folds/data, complete training and deployment checks still
must succeed. A registry failure after a healthy rollout may leave staging running
but blocks validated-release publication; this is not a transaction across Docker
and MLflow. Main promotion remains separate and does not retrain the model.

## Required repository configuration

| Kind | Name | Value |
| --- | --- | --- |
| Variable | MLFLOW_TRACKING_URI | `http://10.17.0.202/mlflow` |
| Variable | MLFLOW_EXPERIMENT_NAME | `flight-delay-development` |
| Variable | MLFLOW_MODEL_NAME | `flight-delay-model` |
| Variable | LAIA_TRAINING_CONFIG | Reviewed training basename, e.g. `configs/training/baseline_delivery.json`; required by Stage6 |
| Secret | MLFLOW_TRACKING_USERNAME | `admin` |
| Secret | MLFLOW_TRACKING_PASSWORD | Enter privately in GitHub Secrets |

No MODEL_MIN variables or MODEL_SELECTION_MODE setting are needed. Existing old
values are ignored. Stage6 model/features/seeds/grids/minima come from the
explicit training JSON, not a fixed logistic-only policy. Credentials are
step-scoped and absent from serving images.

## Code changes

- `.github/workflows/2_delivery.yml`: connection/policy preflight, optional client,
  scoped credentials/container environment, training selection and MLflow lineage
  in candidate/training artifacts. Training cap reduced6g→4g to leave host headroom.
- `scripts/tracking/mlflow_tracking.py`: standard-library authenticated API preflight,
  fixed cross-validation policy, optional SDK operations and exact-release alias approval.
- `scripts/training/train_candidates.py`: shared-sample training, cross-validation selection and
  selected bundle publication. Existing local baseline CLI is preserved.
- `requirements-tracking.txt`: optional mlflow-skinny3.16.0, separate from runtime.
- `scripts/deployment/prepare_build_context.py`: optional exact selected feature configuration.
- `scripts/deployment/release.py`: validate optional MLflow reference while retaining legacy
  manifest compatibility. New Staging approval requires the new reference.
- `.github/workflows/3_staging.yml`: post-rollout registry approval in a named,
  job-labeled, bounded ephemeral container with ownership-checked cleanup.
- `tests/tracking/test_mlflow_pipeline.py`, `tests/tracking/test_mlflow_http.py`: selection, failure,
  policy, lineage, runtime-config parity and actual HTTP/SDK contract checks.

## Rollout and verification

Repository default-branch workflow_run definitions need coordinated reviewed
publication. Updating only develop may leave Delivery/Staging running older
workflow definitions. Do not directly push to develop/main or automatically
merge merely to enable this. Keep exact source-tree matching for main releases.
Credentials must not be supplied to ordinary PR CI. Ensure both VM1 self-hosted
runner accounts can reach the authenticated HTTP endpoint, including from their
Docker containers, and can write the existing shared release storage.

Start with a deliberately bounded development sample during commissioning and
retain source SHA, CI/Delivery/Staging URLs, cross-validation selection report, MLflow run/version,
model checksum/image digest and alias match. Verify network/auth failure, invalid folds and failed staging cannot publish a validated release. Measure VM1
headroom with tracking/PostgreSQL/staging running; 4g is a cap, not a reservation.
Do not add a retraining step on main promotion or consume holdout outcomes here.

Local tests use freshly trained synthetic models, mock clients for local policy
logic, real localhost HTTP for credential/path behavior and an opt-in actual
MLflow3.16.0 server with temporary SQLite for artifact/registry/alias roundtrip.
They do not establish actual VM authentication/routing, PostgreSQL commissioning,
real BTS run capacity, live GitHub settings, successful Actions runs or deployment.

```bash
.laia-venv/bin/python -m pytest tests/tracking/test_mlflow_pipeline.py tests/tracking/test_mlflow_http.py
# Optional full server dependencies must be in a disposable test environment:
LAIA_TEST_MLFLOW=1 python -m pytest tests/tracking/test_mlflow_http.py
```

The server used by the user is HTTP over the existing VPN route by explicit
request. No TLS-only requirement from the discarded local prototype applies.
