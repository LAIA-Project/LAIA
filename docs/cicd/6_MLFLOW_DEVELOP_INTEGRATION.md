# MLflow integration for develop Delivery and Staging

> **Source audit, 11 December 2026 — `final-steps` at `264dc08`:**
> [implemented CI/CD](2_CICD_SUMMARY.md) and
> [reviewed frozen-bundle admission](7_CONFIGURABLE_DELIVERY.md) describe the
> current workflow. `LAIA_FINALIST_MANIFEST` selects the embedded experiment;
> `LAIA_TRAINING_CONFIG` and VM refitting instructions below are historical.
> Delivery evaluates trusted frozen artifacts on DVC Q4, registers the exact
> winner and packages it by digest. Staging approval gates artifact publication;
> production alias update is best-effort after rollout/forwarding checks.
> Historical IPs and original claims below are not current configuration advice.

This branch's release is the four-model December 7 mixed-feature bundle,
not the operational cascade from `feat/probabilistic-delay-features` (`70b7675`).
Shared memory about that later branch's Q4 seed/candidate workflows does not
supersede the four workflow definitions checked out here. No live MLflow or VM
was queried. The parent supplied the dated read-only GitHub evidence below;
this worker made no additional remote requests.

## Supplied live release evidence — 11 December 2026

Parent-session inspection at approximately **13:22–13:26 WET** verified
successful [Delivery 48111304768](https://github.com/LAIA-Project/LAIA/actions/runs/48111304768)
(December 8 16:52 UTC) and
[Staging 48114740458](https://github.com/LAIA-Project/LAIA/actions/runs/48114740458)
(17:09 UTC). This establishes completed mixed-release Q4 and Staging,
superseding earlier pending statements for that release only.

Candidate artifact **16192527180** binds:

| Identity | Recorded value |
| --- | --- |
| Source / tree | `264dc083c48dbac084ab24f98b608c66c1a2ca56` / `67173a1b75e3919455309712a08002b4f0189209` |
| Upstream CI | `48102274074`, develop, success December 8 |
| Winner | `extra_trees`, from report artifact **16190499919** |
| MLflow | `flight-delay-model`, version **13**, run `6f12f60f8cc64fc29ce3d68ffa1a14ea` |
| Predictor SHA-256 | `a3eba2c29b6a741227b310350e2fa45879ef3cdeebcc816db5d03bd88c9fab07` |
| Image | `ghcr.io/laia-project/laia/ml-flask-app@sha256:5788c08b5fd2802b68dc687b66974e28ec226908425c95a2261211d602ab2424` |

The report's common Q4 population contains **1,725,357 rows**; ExtraTrees
macro-F1 is **0.35192966138611564**. See
[all-family results](7_CONFIGURABLE_DELIVERY.md#verified-mixed-release-q4-and-staging--8-december-2026).
Evidence was read as ZIP JSON, without model loading. It records release-time
registry references, not a fresh query confirming current artifacts or aliases.

[Deployment 48107944920](https://github.com/LAIA-Project/LAIA/actions/runs/48107944920)
failed earlier, December 8 16:36 UTC, at **Find staged release with identical
content**. No newer Deployment was found among the inspected latest runs;
successful production rollout is not evidenced. At inspection, default branch
was `main`; CI and Staging were `active`, Delivery and Deployment
`disabled_manually`. Legacy `2_continuous_delivery.yml`,
`3_continuous_staging.yml`, `4_continuous_deployment.yml` records were `active`,
without an execution claim. Later operational-cascade Q4 remains unrun.

## Current configuration and dependencies

| Kind | Name | Checked-out use |
| --- | --- | --- |
| Repository variable | `MLFLOW_TRACKING_URI` | Required HTTP(S) tracking/registry endpoint, no embedded credentials/query/fragment. The workflow supplies no default. |
| Repository variable | `MLFLOW_EXPERIMENT_NAME` | Required experiment name; Delivery creates it if absent on the server. |
| Repository variable | `MLFLOW_MODEL_NAME` | Required registered-model name; only the selected winner becomes a version. |
| Repository variable | `LAIA_FINALIST_MANIFEST` | Optional reviewed tracked manifest, default `configs/finalists/manifest.json`; its embedded experiment controls release admission. |
| Secrets | `MLFLOW_TRACKING_USERNAME`, `MLFLOW_TRACKING_PASSWORD` | Required authenticated API/client access; step-scoped, not runtime-image inputs. Never put values in command examples or records. |

`LAIA_TRAINING_CONFIG`, `LAIA_FEATURE_SELECTION_POLICY`, old `MODEL_MIN_*`
and `MODEL_SELECTION_MODE` do not configure current frozen Delivery.
The [historical November IP recovery](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
reports an updated GitHub tracking URI after VM1 moved to `10.17.0.155`.
The [21 December 2026 inventory](../vm/1_VM-configs.md) now lists VM1 at
`10.17.0.200`. Both `.202` and `.155` are historical. Verify the actual variable,
proxy route, authenticated runner/container connectivity and server allowed-hosts
without changing them.

[`requirements-tracking.txt`](../../requirements-tracking.txt) pins optional
`mlflow-skinny==3.16.0`. This is a **client** pin, not evidence of the live
server version or PostgreSQL/artifact-store health. The API runtime does not
need MLflow credentials/client/network access: it loads the exact model/config
bytes packaged into its image, never a mutable registry alias at startup.
HTTP is explicitly accepted for the VPN tracking route; production telemetry's
HTTPS/CA requirement is a different integration.

## Current frozen evaluation and registry lineage

1. Successful same-repository CI **push** on `develop` admits Delivery and
   pins its tested SHA. The authenticated preflight uses
   `scripts.tracking.mlflow_tracking check` (an experiment-search API read,
   despite HTTP POST). There is no silent local-store fallback.
2. Verify/stage the frozen bundle before pulling Q4 through DVC 3.67.1.
   Current `best_validation` evaluates one validation-selected seed per family;
   legacy bundles average declared seeds. No VM fitting, feature/grid/seed
   search or score minimum is applied by `frozen_delivery.py`.
3. Rank Q4 macro-F1, delayed precision, severe recall, then model name. Q4
   chooses the winning family: it is **selection evidence**, not an untouched
   independent final test, regardless of historical `test.*` naming.
4. [`track_results`](../../scripts/training/frozen_delivery.py) creates one
   MLflow run per finalist. Current runs log `q4_selected.*`,
   `q4_seed_<seed>.*`, all `validation_seed_<seed>.*`, `validation_mean.*`,
   `validation_std.*` and a `q4/<model>-q4.json` report. Legacy uses
   `q4_mean.*`. Finalist reports include experiment/population evidence;
   this is not automatic upload of every local search task.
5. Only the exact winner publishes `model/predictor.joblib`,
   `model/feature_config.json` and `model/report.json`, then registers a
   READY version with source `runs:/<run-id>/model`. This is a generic artifact
   bundle, **not an MLflow pyfunc model**. Nonwinning predictor weights are not
   all uploaded by this tracking path.
6. Candidate JSON pins run ID, model name/version, model/config SHA-256,
   source SHA/tree, CI/Delivery attempt and GHCR digest. Model-version tags bind
   release/source/predictor/config and status. `laia.q4_dvc_md5` records
   the checked-out Q4 pointer on runs and the version;
   `laia.q4_population_sha256` on the version fingerprints population metadata,
   separately from archive bytes/DVC MD5. Current run tags additionally record
   selected seed/predictor and Q4's model-selection role.

The winner's `test.macro_f1` is the deployed member's Q4 metric, not a second
test. Local completed mixed/categorical studies used original ZIPs by explicit
choice, without DVC lineage; optional local DVC verification does not relabel
those runs or automatically register them. See [DVC input modes](../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

## Current approval gates and failure limits

Staging rechecks the release chain and READY version's run/source/release/model
and optional config tags. Only successful image checks, smoke/cleanup,
persistent service replacement and record persistence permit the exact version's
`staging` alias update; registry-client cleanup must also pass before publishing
`staged-<tree>`. A service may be healthy while registry approval fails:
Docker/MLflow/artifact operations are not a transaction.

Main Deployment uses the already-staged **same-tree digest**, without training
or rebuild. Regression comparison uses the production alias, available
`test.macro_f1`/historical Q4 metric and matching population fingerprints.
Lower quality or unavailable comparison is a **warning**, never a veto.
The exact-version `production` alias is attempted only after rollout and local
forwarding verification, but `continue-on-error` makes that update best-effort.
Consequently alias state is not definitive deployment truth, nor is passing
local forwarding proof of VM3 receipt. Inspect run conclusion, deployment record,
running image and telemetry together.

## Checks still needed, not performed here

With separately authorized read-only access, verify authenticated experiment
search from the actual runner/container network; tracking/server/artifact-store
availability; finalist runs and metric roles; registered winner's READY state,
artifact checksums and candidate reference; and exact staging/production aliases.
Record run/version/digest and observation time, never credentials. Inspect the
live four-workflow state again when acting; the dated snapshot above does not
establish default-branch definition parity or continued enablement. Do not
invoke `approve-staging`, `approve-production`, training or workflow dispatch as
an inspection: those write registry/release state.

## Historical implementation record — November 2026

Everything below preserves the earlier chronology, configuration and test
commands, **not current operating instructions or validation rerun for this
audit**. Training-on-Delivery, fixed-logistic claims, `.202` and the old required
variable table are superseded by the current sections above.

Historical requester: jnmonsanto. Local implementation on `codex/mlflow-actions`; no commit,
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

## Historical required repository configuration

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

## Historical rollout and verification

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
