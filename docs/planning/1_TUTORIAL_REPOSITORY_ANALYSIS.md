# Professor's pipeline tutorial: project fit and adaptation review

Reviewed on 13 October 2026. Repository: [joaoplay/laia-tutorial](https://github.com/joaoplay/laia-tutorial). Reviewed main snapshot: `5649bc3c69728c98195227b977a36b80ab232660`.

This is a static review of the README, four workflows, training/serving/promotion/deployment source, tests, container definitions and dependency manifests. All three lockfiles were parsed and their principal versions compared. No GitHub workflows, Docker services, remote MLflow calls or deployment scripts were executed; actual run outcomes and infrastructure connectivity are not verified. The downloaded review checkout is separate from the project. The implementation plan and project code were not changed.

## Overall assessment

The tutorial is a useful teaching baseline for CI → training/delivery → staging → deployment, with Docker, GHCR, MLflow runs and model aliases. It is substantially more complete than the earlier minimal Iris exercise. It does not yet implement the flight prediction task, durable deployment, monitoring or the validation/traceability controls required for this project.

Reuse its stage responsibilities and experiment/promotion concepts. Adapt the code deliberately rather than replacing Iris with a flight CSV and treating a green workflow as completion. The assignment explicitly requires independent implementation beyond the supplied baseline and understanding of the resulting system.

## What the repository actually implements

| Component | Current behavior | Reuse decision |
| --- | --- | --- |
| CI | Runs API/training tests, builds separate training/serving images, publishes to GHCR | Keep structure; separate PR validation from trusted publication |
| Training | Loads Iris, random 70/30 split, tests three logistic-regression C values, picks highest accuracy | Keep experiment-loop idea; replace data/model/validation policy |
| Tracking | Logs C, accuracy, a plot, model signature/example and model artifact; registers winner | Extend to data/splits/features/probabilities/resources and release lineage |
| Promotion | Moves MLflow aliases and image tags through staging/production | Keep labels for visibility; deploy pinned artifact versions/digests |
| Serving | Flask `/predict`, matrix plus caller-supplied columns, numeric predictions | Replace public contract with raw BTS `/classify` batch inputs and named classes |
| Staging | Runs a short-lived serving container and repeats E2E checks on a hosted runner | Move to actual VM1 staging and extend gates |
| Deployment | Starts a container on an ephemeral hosted runner; separate shell script can run a local container | Replace with persistent VM2 rollout/recovery automation |
| Testing | Iris unit examples, mocked API tests, lightweight live HTTP checks | Adapt to actual shared project functions and stronger acceptance gates |
| Dependencies | Python ≥3.13; three uv lockfiles; container installs use frozen sync | Keep lock discipline; choose our compatible runtime and reduce duplication |
| Monitoring/data lineage | Not implemented | Build as planned, with VM3 or VM2 fallback |

Sources: [workflow directory](https://github.com/joaoplay/laia-tutorial/tree/5649bc3c69728c98195227b977a36b80ab232660/.github/workflows), [training](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/training/train_model.py), [serving](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/serving/app.py).

## Release and validation findings to address first

### 1. Originating commit is not carried safely through chained workflows

Delivery and later workflows use `github.sha` and default checkout under `workflow_run`. GitHub documents this event's SHA/ref as the default-branch context, not automatically the exact upstream tested commit. If main advances while an earlier workflow runs, a downstream job can pull an absent/wrong image or use mismatched source/model identity. PR-triggered CI adds further identity differences.

Resolve the trusted upstream run's source identity explicitly at the first handoff, and propagate a release manifest containing original source SHA, originating run, training/serving digests, data/config hashes and MLflow version through every later stage. The third/fourth workflows cannot simply treat their immediate predecessor's context SHA as the original CI identity. Alternatively, use a single orchestrating workflow with reusable stage workflows and explicit outputs. Four conceptual stages do not require four independent events.

Source: [delivery workflow](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/.github/workflows/2_continuous_delivery.yml), [GitHub workflow_run semantics](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run).

### 2. Manual downstream triggers skip their job

Workflows 2–4 expose `workflow_dispatch`, but their only job requires `github.event.workflow_run.conclusion == 'success'`. A manual event lacks that upstream completion object, so the condition does not admit the advertised manual path. Define separate trusted automatic/manual admission rules; manual execution must receive a validated immutable release identity, not implicitly select current moving tags.

### 3. Required E2E tests can all skip when the service is unavailable

The autouse fixture calls `pytest.skip` after its readiness wait fails. A suite containing only skipped tests can exit successfully, allowing later tagging/promotion despite no live inference validation. Required release checks must fail when the service is unavailable and prove tests actually executed. Replace fixed sleeps with bounded readiness polling that includes model availability.

Source: [E2E tests](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/tests/test_e2e.py).

### 4. The model gets a staging alias before validation

Training registers the winner and immediately assigns `staging`. Its 0.85 accuracy assertion occurs only after registration/alias updates; delivery's E2E tests run later still. Thus a failed job can leave a new model visible through staging. Register a candidate without changing environment aliases, then promote only after quality/contract gates pass. Registration alone is legitimate; premature environment promotion is the issue. Training's messages also incorrectly call the staging assignment production promotion.

### 5. Moving image tags and model aliases can diverge

Image `staging`/`production` tags and MLflow aliases are updated separately. Overlapping runs can test or promote artifacts from different candidates. Deployment also sets the model alias to `github.sha`, rather than consistently consuming the exact model version associated with the promoted image. A commit-shaped tag/alias is a convention, not immutable storage: retraining the same commit can replace its target.

Use unique release IDs, immutable image digests, explicit MLflow version/artifact checksums and deployment concurrency controls. Treat friendly aliases as presentation/promotion pointers, not the sole runtime identity. Change aliases only after the corresponding validated transition and keep actual deployed state separately recorded.

Source: [promotion script](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/model-promotion/promote_model.py), [staging workflow](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/.github/workflows/3_continuous_staging.yml).

### 6. Deployment is not a persistent evaluation endpoint

Every workflow uses `ubuntu-latest`. The last job starts its production container on that temporary runner, whose lifetime ends with the job. It neither installs the service on VM2 nor verifies the evaluator-facing route. The README acknowledges this teaching limitation.

Route training/staging to VM1 and production deployment to VM2 through trusted runners/agents. Use persistent Compose service state, readiness verification, restart policy, proxy, event storage and rollback. Separate VM3 monitoring is unchanged from our plan.

The standalone deployment script is not invoked by the workflows. It hard-codes someone else's image/model/server names, loads `.env`, starts in the foreground without a restart policy, and stops/removes the previous service before proving the replacement ready. Its container-presence condition tests command success rather than whether output is nonempty. Replace its lifecycle with the planned release procedure instead of using it unchanged.

Sources: [deployment workflow](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/.github/workflows/4_continuous_deployment.yml), [deployment script](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/deploy/deploy.sh).

## Modeling and feature engineering changes

The three-value C loop is a small manual hyperparameter grid, not a full comparative search/CV strategy. It selects on the same split named `X_test` and reports that winning score; that split is development validation, not independent final testing. There is no temporal evaluation, class/subgroup analysis, probability-based ROC/PR analysis, feature pipeline, class-imbalance strategy or champion comparison.

Replace it with the already planned process:

1. Acquire/version eligible 2022–2023 BTS flights and construct the fixed three-class target from valid arrival delay.
2. Separate predictors/labels and enforce availability before scheduled departure. Historical labels are allowed as supervision, not predictor inputs.
3. Establish chronological development folds and protected final holdout before supervised exploration.
4. Apply the Lab 3-style EDA, H-test/effect-size analysis, train-fitted scaling and PCA/LDA comparisons only to legal predictors within folds.
5. Compare dummy/logistic baselines and a bounded LightGBM challenger; search documented parameter ranges with fixed budgets and independent per-fold preprocessing.
6. Select using macro-F1, severe recall/AP, subgroup stability, uncertainty and cost. ROC-AUC evaluates ranking from probabilities, not returned class IDs.
7. Log data/split/config hashes, fold metrics, ROC/PR plots, preprocessing assets, thread/resource settings and complete model lineage.
8. Freeze the choice and evaluate once on the final holdout; refit for deployment only with the stated distinction between tested and refitted models.

Keep the tutorial's model signatures/input examples, but adapt them to named raw flight fields and the complete preprocessing/model package. Its signature is inferred from an Iris NumPy matrix; that is not our raw-record API contract. The `COMMIT_SHA` alias is helpful evidence, but the script does not explicitly log comprehensive source/data/config lineage. MLflow may supply some automatic tags; verify them rather than relying on them implicitly.

The README mentions precision/recall logging, while the actual script explicitly logs only accuracy. Its quality-gate exercise is a proposal to implement, not an existing validation module, and its Iris thresholds must not be transplanted to flight delays.

Source: [training source](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/training/train_model.py), [README exercise](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/README.md).

## Serving changes

Flask is allowed; switching to FastAPI is an engineering preference, not an assignment requirement. The necessary change is the contract: `/classify` takes an `instances` array of raw BTS records and returns ordered `classifications` containing the three specified strings. Add typed validation, scheduled-time normalization, optional-field policies, unseen-category handling and exact batch invariance/parity tests.

Currently `/health` returns success even without a model; this is liveness-like, not readiness. Separate the two and reject deployment readiness until the complete predictor is available. The application catches startup loading failure and invites callers to use `/reload`; production should instead start with verified artifacts and fail readiness on incompatibility.

`/reload` is an unauthenticated GET that mutates the loaded model. Remove it from the public evaluator surface or restrict a deliberately designed administrative operation. `/model-info` queries the current alias, so it can report a version different from the already loaded model if the alias has moved; store and report actual loaded release identity. Its comment equating an MLflow run ID with a commit SHA is incorrect.

Serving loads artifacts remotely from MLflow on startup/reload. For our initial project release, embed the complete small predictor in the immutable image or prefetch a pinned/checksummed artifact before startup. This permits production recovery without VM1 connectivity. The current app uses Flask's development server; deploy a proper WSGI server if retaining Flask, or Uvicorn with our proposed FastAPI service. Avoid returning raw exception detail publicly; keep diagnosis in structured logs.

Source: [serving source](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/serving/app.py).

## Tests, dependencies and operational controls

- Training tests reproduce standalone scikit-learn Iris examples rather than importing/exercising the actual training function. They will not catch defects in that pipeline's registration, promotion, data or selection logic. Replace with tests of our implemented modules and a small complete-pipeline integration test.
- A test named concurrent predictions sends requests sequentially; it is not a concurrency test. The no-model E2E test is an empty `pass`. Negative tests allow either 400 or 500, which can conceal server failures for malformed input. Tighten expected behavior and remove placeholder coverage claims.
- Mock API predictions always contain three values, including in a one-record test that checks only that predict was called. Add count/order checks, duplicates and single-versus-batch parity.
- `pytest.ini` points test discovery to nonexistent `ci-tests`; explicit workflow paths bypass this mismatch, but bare pytest discovery should be corrected.
- All workflows use `permissions: write-all`. Limit permissions by job, and prevent PR validation from publishing/deploying. `workflow_run` can access privileged credentials after less privileged runs, so explicitly verify event/repository/branch trust before consuming artifacts; do not copy this chain onto internal runners unchanged.
- The three lockfiles currently resolve the same principal packages: MLflow 3.4.0, scikit-learn 1.7.2, Flask 3.1.2, pandas 2.3.3, NumPy 2.3.3 and pytest 8.4.2. This is useful consistency at this snapshot, but independent manifests can drift. Training's requirements file is another divergent declaration and is not used by its Dockerfile. Use one authoritative dependency strategy with lean runtime groups/images and frozen CI installs.
- `.gitignore` ignores every notebook. Our EDA notebook is part of the planned evidence, so deliberately version selected notebooks with controlled outputs. Serving currently includes test/plot dependencies and a larger base image; reduce its footprint when adapting.
- On self-hosted runners, add always-run cleanup for temporary tests, unique container names/ports, resource limits and deployment concurrency. Hosted runners hide some leftover-state issues that appear on persistent hosts.

Sources: [tests](https://github.com/joaoplay/laia-tutorial/tree/5649bc3c69728c98195227b977a36b80ab232660/tests), [pytest configuration](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/pytest.ini), [CI workflow](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/.github/workflows/1_continuous_integration.yml).

## Missing assignment capabilities

There is no BTS ingestion/eligibility/feature availability audit, raw-flight API, future-period validation, data provenance system, persistent VM provisioning, Prometheus/Grafana setup, prediction event persistence, delayed-label matching, data drift analysis, airline/airport degradation monitoring, alert policy, rollback verification or CT/DVC implementation. These are work to add, not bugs in an Iris teaching example.

The existing implementation plan covers these requirements. Keep the professor's four-stage terminology but map it to our layout: hosted CI → VM1 training/registry and actual staging → pinned production release on VM2 → independent monitoring on VM3 (VM2 with a VM1 availability probe in fallback).

## Recommended adaptation order

1. Preserve the tutorial snapshot as a reference and document attribution; no license file was present in the reviewed tree, so clarify reuse/redistribution expectations before publishing copied material broadly.
2. Correct source identity, event admission, required-test failure behavior and premature promotion before trusting automation.
3. Implement shared BTS ingestion/features/model evaluation and the actual `/classify` contract with sample data.
4. Extend experiment lineage, metric selection and quality gates; register candidates without prematurely moving environment aliases.
5. Provision actual VM1 staging/VM2 production and consume immutable releases with recovery tests.
6. Add prediction persistence from the first evaluation release, followed by VM3/fallback delayed-label and subgroup monitoring.
7. Complete bounded challenger tuning and report evidence, then optional DVC/CT.

The appropriate reuse is the tutorial's pipeline skeleton plus independently implemented flight-specific data, validation, reliability and monitoring behavior. Reproducing its four workflow files alone cannot demonstrate the assignment's full outcome.
