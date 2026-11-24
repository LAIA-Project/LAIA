# LAIA - Group 6

End-to-end MLOps project for **flight arrival-delay severity**, Advanced
Artificial Intelligence Laboratory 2026-2027.

| Student | Student number | Class |
| --- | --- | --- |
| José Nuno Monsanto | 2006124316 | PL3 |
| André Silva | 2020228054 | PL2 |
| Bruno Su Du | 2022227171 | PL2 |
| Miguel Santos | 2024129272 | PL2 |

## Contents

- [Production access for evaluation](#production-access-for-evaluation)
- [Project baseline](#project-baseline)
- [Infrastructure and deployment](#infrastructure-and-deployment)
- [Python execution flow](#python-execution-flow)
- [Docker images and deployed artifacts](#docker-images-and-deployed-artifacts)
- [Current state and evidence](#current-state-and-evidence)
- [Architecture and file ownership](#architecture-and-file-ownership)
- [Local setup](#local-setup)
- [Data, labels and legal predictors](#data-labels-and-legal-predictors)
- [Feature-only notebook](#feature-only-notebook)
- [Configurations: models, features, projections, grids and seeds](#configurations-models-features-projections-grids-and-seeds)
- [Training, ranking and one final model](#training-ranking-and-one-final-model)
- [Pipeline, configurations, variables and data splits](#pipeline-configurations-variables-and-data-splits)
- [Serving and the batch API](#serving-and-the-batch-api)
- [MLflow and release workflows](#mlflow-and-release-workflows)
- [Monitoring](#monitoring)
- [Validation and troubleshooting](#validation-and-troubleshooting)
- [Documentation organization](#documentation-organization)
- [AI-assisted development and shared context](#ai-assisted-development-and-shared-context)

## Production access for evaluation

**Production VM: `10.17.0.230` (VM2, `laia-prod`).** Connect from the
university network or its VPN; this private IP is not publicly Internet-routable.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | [http://10.17.0.230/health](http://10.17.0.230/health) | Model and enabled monitoring-storage readiness |
| GET | [http://10.17.0.230/openapi.json](http://10.17.0.230/openapi.json) | Machine-readable contract for the loaded model |
| POST | [http://10.17.0.230/classify](http://10.17.0.230/classify) | Ordered batch classification |
| POST | [http://10.17.0.230/labels](http://10.17.0.230/labels) | Evaluator outcome callback after the leaderboard-enabled release |

`/classify` requires a POST client; opening its link in a browser sends GET.
The application has no homepage or Swagger UI route. Example request:

```bash
curl --fail-with-body http://10.17.0.230/classify \
  -H 'Content-Type: application/json' \
  -d '{"instances":[{"FL_DATE":"2023-03-15","OP_UNIQUE_CARRIER":"AA","ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":800,"CRS_ARR_TIME":1050,"CRS_ELAPSED_TIME":350,"DISTANCE":2475}]}'
```

The current source accepts up to 2,000 instances and 8 MiB per request. `request_id`
and `mode` are optional, and other top-level fields are ignored. The ordered response
has shape `{"classifications":["on_time"]}`. Invalid rows receive `on_time` in their
original positions. Use the deployed OpenAPI document for the active contract.
Real requests enter the production prediction ledger when monitoring is enabled.
The separate HTTPS `/metrics` route is restricted to monitoring hosts and requires
a read token; it is not an evaluator endpoint.

**Deployment boundary:** the local default now includes scheduled arrival. The
previously checked production model still exposed seven inputs; it must be
retrained, registered, packaged and promoted before that API changes. Its loaded
OpenAPI contract remains the authority for requests.

Verification on **8 November 2026**: a direct `GET /health` returned HTTP 200,
`ready: true` and `monitoring_ready: true`. The OpenAPI and classification routes
are defined in the serving source; this documentation review did not send a
production prediction. The latest successful deployment inspected was
[Deployment attempt 2](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308/attempts/2),
completed at 16:09 UTC. Later training runs are not evidence of a newer deployment.

## Project baseline

The project baseline is **set up with
[baseline_delivery.json](configs/training/baseline_delivery.json)**: a deliberately
bounded, fixed-model first stage that compares how the flight date and scheduled
clock are encoded and whether a projection helps, before we spend effort on more
models or on feature selection. It does not assume that any encoding or projection
is already best, and it is **not** the final comparison: the next stage of
development explores more models and more feature options (see below).

| Setting | Baseline (`baseline_delivery.json`) |
| --- | --- |
| Classifier | Logistic regression only; `max_iter: 1500` |
| Hyperparameter search | None: `search.enabled: false`, one fixed parameter set |
| Selected predictors | Airline, origin, destination, scheduled duration, distance, flight date, scheduled departure and scheduled arrival; `drop_sources: []` retains all eight groups |
| Date encodings | Numerical, categorical and cyclical (3) |
| Clock encodings | Numerical, categorical and cyclical (3); the same choice applies to departure and arrival |
| Numeric scaling | Robust only |
| Feature representations | No projection; PCA retaining 95% variance on numeric-only or all encoded inputs; LDA with up to two components on numeric-only or all encoded inputs (5) |
| Notebook feature-selection export | **Not used** in this stage: `feature_selection.enabled: false` |
| Development period | January 2022–September 2023; up to 10,000 retained flights per configured historical split |
| Validation | Five chronological expanding outer folds; `inner_folds: 3` is declared but unused because nothing is searched |
| Sampling seeds | Three seeds: 42–44; classifier and final-refit seeds fixed at 42 |
| Ranking | Development macro-F1 selects one recipe per model family; Q4 macro-F1 selects the best finalist, with delay precision then severe recall as tie-breakers |
| Quality minima | `selection.minimum: {}` explicitly imposes no minimum precision or recall |
| Q4 comparison | Full eligible October–December 2023 dataset; `selection.q4_comparison: {"seed": 42}` omits `max_rows`, so no cap applies |
| Final export | Enabled: refit the family champion on development only, compare frozen finalists on Q4, then export/register the exact winner without another fit |
| Workload limits | 3 × 3 × 1 × 5 = 45 procedures, 135 seed/procedure runs (`max_runs: 135`), 675 outer fits plus one refit (`max_fits: 676`) and no inner fits; 256 MiB dense-array guard |

**Macro-F1** gives each delay-severity class equal importance.
**Delayed-flight warning precision** measures how often a moderate/severe warning
corresponds to an actual delay of at least 15 minutes; it does not establish
correct severity. Recall, class-specific metrics and confusion matrices remain
visible alongside it.

### What comes next

The baseline is the first of several stages. The next stage of development will:

- **Add more models.** Only logistic regression runs now, so a single finalist
  reaches Q4. Adding families to the `models` list (the 14 available families are
  listed in [all_models.json](configs/training/all_models.json)) turns Q4 into a
  best-of-each-family tournament.
- **Explore more features.** Additional date encodings (cyclical plus ordinal-day
  trend), scalers (standard, max-absolute, none), per-model grid search and the
  **notebook-driven, fold-local source selection** described in
  [the algorithm section](#source-selection-algorithm-step-by-step).
  [delivery.json](configs/training/delivery.json) is the first such expansion: it
  is export-enabled (`feature_selection.enabled: true`, pinned to
  `configs/training/policies/feature-selection-policy.json`), searches
  `C: [0.1, 1.0, 10.0]`, varies four date × three clock encodings, four scalers and
  five projections, runs five seeds and adds a selector counterpart for every
  recipe. That is 480 procedures, 2,400 runs, at most 498,073 fits and 1,320,256
  association tests. Its runtime and memory are **unmeasured** against the
  480-minute Delivery workflow limit, so it is not a commissioned release
  configuration.

Neither configuration is a claim of a trained winning recipe, achieved flight-data
scores or a deployed release. Q4 is **selection/validation data**, not an
independent final test, because it determines the deployment winner.

Which file runs in hosted Delivery is decided only by the repository variable
`LAIA_TRAINING_CONFIG`; neither filename alone proves the live setting or the
configuration inside a running image. To select the baseline for Delivery, set
`LAIA_TRAINING_CONFIG=configs/training/baseline_delivery.json`; an export-disabled
file takes **no** `LAIA_FEATURE_SELECTION_POLICY`. To select `delivery.json`, set
`LAIA_TRAINING_CONFIG=configs/training/delivery.json` **and**
`LAIA_FEATURE_SELECTION_POLICY=configs/training/policies/feature-selection-policy.json`.
These remote settings have not been changed by this documentation. The release flow
starts after a reviewed PR is merged into `develop`; it registers the selected
winner in MLflow and pins that exact model/version for Staging. See
[baseline usage and preflight](docs/usage/6_BASELINE_DELIVERY.md) and
[the pipeline description](#pipeline-configurations-variables-and-data-splits).

**New user? Start with [the usage guide](docs/usage/0_START_HERE.md).**

## Infrastructure and deployment

The recorded three-VM allocation is shown below. Addresses/roles come from the
[VM inventory](docs/vm/1_VM-configs.md); resource sizes are the documented allocation,
not a new live hardware or database audit. The direct live check in this review
was VM2 API readiness; other service details rely on the linked operational records.

| Host | Address | Allocation | Documented services and role |
| --- | --- | --- | --- |
| VM1 `laia-dev` | `10.17.0.202` | 6 vCPU, 8 GiB RAM, 50 GB disk | MLflow/model registry and PostgreSQL backing store; separate `flight-training` and `flight-staging` Actions runners; persistent staging API on host loopback port 8001 behind Nginx |
| VM2 `laia-prod` | `10.17.0.230` | 2 vCPU, 4 GiB RAM, 25 GB disk | `flight-production` runner; Nginx port 80 to API on loopback 8000; persistent prediction spool and independent forwarding shipper |
| VM3 `laia-monitor` | `10.17.0.166` | 2 vCPU, 4 GiB RAM, 25 GB disk | Central monitoring service, Prometheus, Grafana, Alertmanager and supporting exporters/probes; HTTPS ingress configuration |

```mermaid
flowchart LR
    PR[Reviewed PR to develop] --> CI[Hosted GitHub Actions CI]
    CI -->|successful develop push CI| Train[VM1: Delivery runner]
    BTS[Official BTS archives] --> Train
    Train --> MLflow[VM1: MLflow registry]
    Train --> Registry[GHCR: immutable serving image]
    Registry --> Stage[VM1: Staging runner and API]
    Stage --> Record[Validated staged release artifact]
    Record -->|reviewed promotion to main; identical source tree| Prod[VM2: Deployment runner]
    Registry --> Prod
    Prod --> API[VM2: Nginx and flight API]
    API --> Spool[VM2: persistent SQLite spool]
    Spool --> Shipper[Independent shipper]
    Shipper -->|authenticated HTTPS| Monitor[VM3: monitoring and dashboards]
```

1. A reviewed merge to `develop` runs hosted CI. Successful **push CI on develop**
   admits Delivery on VM1; PR/manual CI alone does not start the release chain.
2. Delivery checks out the tested SHA, admits the configured workload, builds a
   temporary CPU training environment, obtains BTS archives, trains and registers
   one exact selected predictor in MLflow, then publishes a serving image to GHCR.
   A candidate manifest binds the source SHA/tree, model/config hashes, image
   digest, registry version and release identity.
3. Staging pulls that digest on VM1, checks provenance and predictions, replaces
   the persistent staging service with rollback on failed smoke checks, approves
   the matching MLflow version and uploads a `staged-<tree>` artifact.
4. A separately reviewed push/merge to `main` triggers Deployment on VM2. It must
   find a successful staged artifact with an identical Git source tree. It prepares
   monitoring, deploys the exact image digest and verifies forwarding. It never
   retrains or selects a new registry model. Rollout attempts to restore the
   previous API container if the candidate fails; persistent monitoring storage
   survives replacement.

GitHub orchestrates these jobs; the self-hosted runners execute Docker locally
on their respective VMs. Nginx is host ingress, outside the serving image.
The release workflows do not provision the VMs or automatically redeploy the
whole VM3 observability stack. Monitoring images, host secrets, TLS and persistent
storage have their own operator lifecycle.

Recorded production release on 8 November: `r42479334113-1`, source
`093480d165e605e1b5867e4ecd9047d678f76113`, image
`sha256:870e585ed9b66795b18b4cca1d26d76cb8fd05508c59c64ea58cff1d66fca5b9`.
Deployment ran from `main@e8e0189`; different commit SHAs are accepted only with
matching source trees. Bruno's recorded VM2 image repair and successful rerun
are in [the project state](docs/memory/PROJECT_STATE.md).
VM3 package-layout refresh, VM2's older host bundle and monitoring-image registry
delivery remain follow-ups in [M11](docs/memory/OPEN_FINDINGS.md).
The production health response verifies readiness, not predictive quality or
complete monitoring acceptance.

## Python execution flow

The project's own library is **`laia_flights`**. The `scripts` package provides
command-line orchestration around it; these modules are not separate third-party
libraries. The shared execution path is:

```text
scripts.training.delivery.main
  -> features.load_config + delivery_config + experiment_plan
  -> train_delivery -> scripts.training.run_experiments.run_experiments
  -> training.run_training
       -> data.development_sample (eligible, valid pre-Q4 records)
       -> configuration.configurations (declared recipes)
       -> evaluate_procedure -> tune_parameters (when search is enabled)
       -> configuration.fit_research
            -> features.extract_rows
            -> fitted representation -> registry.make_classifier
            -> models.predictor.FlightPredictor
       -> rank_procedures -> refit_procedure (development only)
       -> compare_finalists -> q4.prepare_population/evaluate_population
       -> exact winner + tracking registration
  -> export_winner (verify/copy matching model and configuration; no refit)
```

`fit_research` constructs the estimator pipeline with the configured numeric/
categorical representation, optional projection and classifier. Numeric scaling,
category vocabulary, PCA/LDA and classifier state are learned within training
partitions. `FlightPredictor` stores the fitted estimator **and** a frozen copy
of the extraction configuration. Training writes the exact selected bundle;
Delivery copies its predictor to the historical image path `model_data/model.pkl`.
That filename holds the flight predictor, not the retired Iris model.

At inference:

```text
Docker CMD -> flight_app.main -> joblib.load(trusted full predictor)
  -> serving.api.create_app(predictor, optional matching config)
  -> POST /classify -> features.normalize_record (each row)
  -> valid rows in batches -> FlightPredictor.predict -> features.feature_rows -> fitted estimator.predict
  -> ordered {"classifications": [...]} with on_time for invalid rows
  -> optional after_request -> MonitoringStore.record_request
```

The predictor's embedded configuration is authoritative unless an explicitly
supplied config has the same fingerprint. Serving transforms inputs with the
already fitted vocabulary/scaler/projection; it neither fits nor queries MLflow.
`/openapi.json` is generated by `serving.contract.openapi_document` from that
loaded config. `/health` checks model presence and, when enabled, spool writability.
Monitoring persistence failure makes the request fail with 503 rather than
acknowledging an event that was not durably recorded.

| Project component | Main external dependencies | Role |
| --- | --- | --- |
| `data`, `features` | Python CSV/ZIP/JSON/date utilities; Requests in acquisition; NumPy/SciPy in studies | Archive admission, sampling, deterministic raw-feature extraction and descriptive evidence |
| `training`, `models` | scikit-learn, NumPy, SciPy, joblib; XGBoost/LightGBM for selected families | Chronological evaluation, preprocessing, custom centroid/Fisher rules, classifier adapters and complete predictor serialization |
| `features.study`, `features.plots`, notebook | SciPy, pandas, Matplotlib and Jupyter tooling | Descriptive feature analysis and figures |
| `serving` | Flask/Werkzeug and the predictor runtime | Batch validation, readiness, contract and inference |
| `scripts.tracking.mlflow_tracking` | Optional `mlflow-skinny` | Experiment evidence, exact-model registration and Staging approval |
| `monitoring` | SQLite/JSON/date utilities, Requests, Flask; Waitress for central services | Durable events, authenticated transport, labels, reports and metrics |

Configuration enters at explicit boundaries:

| Configuration | Loaded by | Purpose |
| --- | --- | --- |
| `configs/flight_features.json` | `features.load_config`, training/feature CLI and model-free serving | Raw schema, aliases, labels, time splits, model batch size and deterministic extraction profiles |
| `configs/training/<name>.json` and `schema.json` | Delivery/experiment CLI and `training.configuration` | Model subset/parameters, feature grids, projections, folds/seeds, ranking, export and resource admission |
| Selected `feature_config.json` plus embedded predictor config | Delivery export/build context and serving factory | Bind the winning fitted recipe to runtime validation and extraction |
| Actions variables/secrets | Workflow environment and MLflow adapter | Select reviewed training JSON and tracking endpoint/identities/authentication; secrets remain outside images |
| `deploy/monitoring/` JSON/YAML and host `producer.env` | Monitoring CLI, Compose and `producer_runtime` | Thresholds, scrape/probe targets, service wiring, immutable monitoring image and credential-file paths |

See [configuration guide](docs/usage/1_CONFIGURATION.md) for individual keys.

## Docker images and deployed artifacts

Docker packages and runs processes; GitHub Actions performs deployment by pulling
and starting the verified images. The repository defines distinct image roles:

| Definition | Contents and runtime behavior |
| --- | --- |
| [Training Dockerfile](deploy/training/Dockerfile) | Pinned Python 3.10 CPU dependencies, experiment schema and MLflow client. Delivery mounts an isolated source/work directory and read-only BTS cache; it runs training, then cleans up the job container/image. This is not the API image. |
| [Root Dockerfile](Dockerfile) | Pinned Python runtime plus `libgomp1`, runtime dependencies, `flight_app.py`, Python package, selected feature JSON and exact predictor at `model_data/model.pkl`. Runs as UID/GID 10001:10001, listens on container port 8000 and loads the predictor once at startup. |
| [Monitoring Dockerfile](deploy/monitoring/Dockerfile.monitoring) | Package/monitoring CLI plus Waitress dependencies; default central service on 8002. Compose also uses this image for the independent shipper and initialization commands. Persistent SQLite state is mounted outside the image. |
| [Serving overlay](deploy/monitoring/Dockerfile.serving-overlay) | Commissioning tool that overlays monitoring/serving code onto a verified base image while retaining its model/config. Ordinary releases use the root Dockerfile. |

`prepare_build_context.prepare_context` creates an allowlisted runtime context;
[.dockerignore](.dockerignore) also defaults to deny. Raw BTS data, notebooks,
training reports, Git metadata, VM notes/credentials and the MLflow client are
excluded. The selected predictor contains the learned preprocessing, so no
precomputed feature CSV, training run or notebook executes when Docker starts it.
VM1 staging maps loopback `8001` to container `8000`; VM2 production maps loopback
`8000` to container `8000`, with the professor-facing port-80 Nginx proxy in front.
The inference entry point currently uses Flask's server; the monitoring central
service uses Waitress. TLS terminates at host ingress where configured.

## Current state and evidence

The current system includes:

- All eight legal predictor groups by default, including scheduled arrival;
  explicit `drop_sources` controls exclusions consistently through training/export/serving.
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
It additionally exports a **feature-selection policy** (`feature-selection-policy.json`)
that a training configuration can pin; the algorithm, its formulas and how
configurations consume it are described in
[Source-selection algorithm, step by step](#source-selection-algorithm-step-by-step).

### Configure and run the analysis

Install [the development dependencies](requirements-flight-dev.txt), select the
project's Python 3.10 kernel, and open the notebook from the repository root or
`notebooks/`. Declare the input population, sample size and seed **before**
examining results, then run all cells in order.

| Environment variable | Meaning |
| --- | --- |
| `LAIA_NOTEBOOK_INPUTS` | Optional JSON array of existing input archive paths; marks the run as an explicit subset |
| `LAIA_NOTEBOOK_SAMPLE_LIMIT` | Maximum retained training-sample rows, default 2,000; this caps the sample, not the archive scan |
| `LAIA_NOTEBOOK_SEED` | Reservoir-sampling and plot-display seed, default 42 |
| `LAIA_NOTEBOOK_OUTPUT_DIR` | New output directory; defaults to `artifacts/feature-evidence-<UTC timestamp>` |

Without an input override, `data/raw/bts/manifest.json` must describe all 24 months
of 2022–2023, but the notebook opens only the configured **2022 training archives**.
An explicit subset can be used for a smaller study; it is recorded as a subset,
not full-population evidence. Future-period labels are withheld before eligibility
and label construction.

The notebook loads `configs/flight_features.json` for raw-field availability,
validation, labels and temporal splits. It uses `development_sample` with the
`cyclical_with_arrival` profile to admit a common population with valid values
for all eight candidate source groups, including scheduled arrival. Cancelled,
diverted, invalid-label and invalid-required-input flights are excluded with counts.
Missing/invalid field counters overlap, so do not add them as exclusive exclusions.
The reservoir sample is not class-balanced and may omit rare airports or airlines.

### What the notebook does

1. **Audit availability and data quality.** Display which fields are known before
   departure, why outcome/audit fields cannot be predictors, population exclusions
   and sampled class support.
2. **Describe the candidate features.** Derive numeric calendar and local scheduled
   hour/minute components for diagnostics; keep carrier and airports nominal.
   Produce summary statistics and class-conditioned distributions. These diagnostic
   coordinates do not choose the eventual predictive encoding or scaling.
3. **Inspect associations and redundancy.** Compare numeric features across classes
   with Kruskal–Wallis tests and nominal features with chi-square tests. Report
   effect sizes and Benjamini–Hochberg adjusted q-values. Calculate numeric-only
   Spearman correlations to inspect redundancy, such as distance versus duration.
   Section 3a also compares all twelve date/clock encoding recipes on the same
   sample: raw-to-derived examples, categorical cardinalities, extracted and
   estimated one-hot dimensions, and descriptive association diagnostics.
   Synthetic probes verify midnight continuity, leap days, actual month lengths
   and complete sin/cos pairs. Different effect measures are not comparable
   ranking scores; predictive encoding selection remains in training.
4. **Inspect support over time and groups.** Tabulate observed class proportions
   by training month, airline and origin, always alongside sample counts. These
   are label frequencies, not model precision/recall or production drift measures.
5. **Save evidence and optionally record human review.** Persist reproducibility
   metadata and analysis results. A reviewer may mark each raw source `consider`
   or `exclude`, with a rationale; statistical significance never selects it
   automatically.
6. **Export the feature-selection policy.** Score all eight raw sources for each of
   the twelve date × clock encodings on the training sample (four whole-date blocks,
   class-balanced sampling, effect sizes, within-family points and stability) and
   write the versioned `feature-selection-policy.json`. Its rankings are exploratory;
   training reuses only the policy settings and compatibility contract and
   recomputes scores inside each training partition.

### Exported analysis artifacts

Every completed run writes the following files into its new output directory.
CSV files can be inspected in a spreadsheet; PNGs are ready for visual review;
JSON preserves structured evidence for reproducibility and subsequent decisions.
The notebook source itself should retain empty cell outputs.

| Export | Contents and analytical use |
| --- | --- |
| `feature-evidence.json` | Consolidated training-only evidence: sample/date/class support, field availability, exclusions and field-audit counts, associations, subgroup counts/proportions and limitations. Includes the diagnostic configuration, sample cap/seed, input scope and input/source/config hashes so the study can be traced and reproduced. |
| `encoding-diagnostics.json` | Twelve date/clock recipes evaluated descriptively on the same training sample, with extracted examples, categorical cardinalities, dimension estimates, association diagnostics and synthetic boundary checks. No fitted encoding or predictive winner; coordinate-wise sin/cos tests are not a joint circular test. |
| `training-feature-summary.csv` | Per-feature descriptive statistics from pandas, including numeric ranges/quantiles and categorical cardinality/frequencies where applicable; inspect distributions, constants and unusual values in the retained sample. |
| `training-distribution-<feature>.png` | One plot per derived feature: numeric distributions by severity or categorical class proportions with support. Numeric plots display at most 600 seeded points per class; association calculations still use the complete retained sample. Rare categories are grouped only for display. |
| `training-associations.csv` | Feature kind, sample size/cardinality, test method/statistic, p-value, adjusted q-value, effect size and status; assess exploratory association strength rather than automatic keep/drop decisions. |
| `training-spearman-correlation.csv` | Numeric-feature correlation matrix; inspect potentially redundant inputs. Undefined correlations for constant columns remain unavailable rather than being treated as zero. |
| `training-correlation-spearman.png` | Annotated heatmap of that matrix, with undefined entries marked `n/a`; useful for visual redundancy review. |
| `training-subgroups-FL_DATE.csv` | Monthly sample counts and class proportions; inspect training-period coverage and variation. |
| `training-subgroups-OP_UNIQUE_CARRIER.csv` | Airline sample counts and class proportions; identify sparse groups and differences in observed severity frequencies. |
| `training-subgroups-ORIGIN.csv` | Origin-airport sample counts and class proportions, with the same support caveat. |
| `training-support-monthly-labels.png` | Monthly class-proportion curves; visualize the training sample's temporal variation. |
| `feature-selection-policy.json` | Versioned policy artifact: scoring settings, source/class/feature-contract compatibility, provenance hashes and exploratory per-encoding rankings. Copy a reviewed file to `configs/training/policies/` to let a configuration use it. |
| `reviewed-feature-shortlist.json` **(optional)** | Reviewer, `consider`/`exclude` decisions and rationale for every raw source, plus evidence/config hashes. Written only when `REVIEWER` and all eight entries in `FEATURE_DECISIONS` are supplied in the review cell. |

No fitted model, scaler, category vocabulary, PCA/LDA projection or production
feature matrix is exported by this notebook. The policy artifact is a scoring
specification plus exploratory evidence, not a selected feature set. Small p-values, correlations and
sampled subgroup differences do not establish causality or predictive utility;
shared days/routes and sparse categories limit statistical interpretation.

The reviewed shortlist is a **handoff document**, not executable configuration.
Translate its hypotheses into explicit `configs/training/` alternatives, including
`drop_sources` for source exclusions. The training engine then compares complete
recipes with fold-fitted preprocessing and chronological evaluation, and exports
the selected predictor/configuration separately. Neither running the notebook nor
exporting the shortlist changes the active profile, registers a model or deploys
anything. See [notebook instructions](docs/usage/2_FEATURES_AND_TRAINING.md#2-feature-only-notebook).

### How feature engineering was carried out

The historical [five-seed feature study](docs/feature-engineering/8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md)
compared 36 logistic recipes (four date encodings, three departure-clock encodings,
three scalers), followed by conditional feature-group ablations. It used 10,000
retained flights per historical split for each seed 42–46 and five expanding
2022 folds. The 21 pre-Q4 archive inputs were eligible for sampling; Q4 was not
opened and the outer 2023 sample did not select the recipe.
Categorical date/clock with robust scaling had mean macro-F1 **0.318135**, only
**2/5** seed wins and **1.16%** mean severe-delay recall. Its lead over MaxAbs was
just 0.000079, so the study does not establish a reliable universal winner.
The later explicit frozen-recipe decision and the broader comparison configuration
are separate subsequent choices, not results of a new experiment.

The current notebook was subsequently made feature-only: it generates descriptive
artifacts and a manually reviewed shortlist. The shared Python training engine
performs predictive encoding/scaler/model comparisons. Extraction creates date
and local scheduled-clock components, categorical carrier/airports, duration
and distance; fold-fitted representations turn them into numeric/sparse inputs.
Evidence and fitted bundles are written under ignored `artifacts/`; raw ZIPs and
manifest remain under ignored data storage. They are not baked into serving images.

### Source-selection algorithm, step by step

**Why this exists.** The model consumes eight raw sources (airline, origin,
destination, scheduled duration, distance, flight date, scheduled departure and
scheduled arrival). Whether every source helps, and how many are worth keeping, is
an empirical question. Picking sources by hand, or by a significance threshold on
the whole data set, is fragile and can leak validation labels into the choice. The
algorithm therefore (1) summarises how strongly each source separates the three
severity classes using **training-only** data, (2) **recomputes** that ranking inside
every training partition at training time, and (3) lets the **validation score**, not
the ranking itself, decide how many sources to keep. Rankings are evidence; only a
fold-local validation result selects features.

```text
Notebook (2022 training data only)   ->  feature-selection-policy.json   (policy + exploratory rankings)
Training, each outer training set    ->  rank sources inside each inner-training split
                                         search top-k (k = 1..8) x hyperparameters on inner validation
                                         rescore the outer training set, fit top-k*, score the outer fold
Development refit                   ->  rescore all development rows, refit with the chosen k
Q4 (October-December 2023)           ->  frozen inference only; never ranks sources or tunes anything
```

#### A. Scoring one training split

Inputs are a training split's flights and labels, one date/clock encoding recipe
and the policy values `B = n_blocks` (4), seed (42) and `λ = stability_lambda` (1).
Let `K = 3` be the number of classes.

1. **Cut the dates into `B` blocks.** Sort the distinct flight dates and split
   them into `B` consecutive blocks of **whole dates** so each block holds about
   `N/B` flights. A date is never split, and boundaries use only dates and counts,
   never labels.
2. **Balance the evidence.** Let `n(b,c)` be the number of flights of class `c`
   in block `b`, and set the shared sample size
   `m = min over all blocks b and classes c of n(b,c)`.
   Draw `m` flights of every class from every block without replacement, with a
   seeded generator, so each block contributes `K·m` flights with equal class
   shares. The same sampled rows are used for every source and encoding. There is
   **no minimum-support threshold**; a block missing a class makes the score
   mathematically undefined and fails explicitly.
3. **Extract the encoded coordinates.** Each raw source becomes one or more
   logical features (for example, month/day/weekday for the date). A cyclic
   feature contributes two coordinates, `sin` and `cos`.
4. **Measure each coordinate's association with the class.** Numeric and cyclic
   coordinates use the Kruskal–Wallis statistic `H` over the `K` classes (`n`
   sampled flights) and a clipped effect size; categorical coordinates use the
   chi-square statistic `χ²` of the category × class table (no continuity
   correction) and a bias-corrected Cramér's V:

   ```text
   η²_H = max(0, (H - K + 1) / (n - K))

   φ²   = χ² / n                       (table with r rows, c = K columns)
   φ̃²  = max(0, φ² - (r-1)(c-1)/(n-1))
   r̃   = r - (r-1)²/(n-1)             c̃ = c - (c-1)²/(n-1)
   Ṽ    = sqrt( φ̃² / min(r̃-1, c̃-1) )
   ```

   A constant coordinate has effect 0. The raw (uncorrected) V and the fraction
   of expected cell counts below 5 are saved; sparse cells only **warn**. There is
   no category pooling, no p-value gate and no Benjamini–Hochberg vote. An
   undefined statistic stops with an explicit error instead of becoming 0.
5. **Combine coordinates into one effect per source `s`.** Average the `sin` and
   `cos` effects of a cyclic feature first, then take the equal mean over the
   source's logical features: `E(s)`.
6. **Convert effects to within-family points.** η²_H and Ṽ are not comparable,
   so numeric-type sources and categorical-type sources are ranked separately
   (airline, origin and destination are always categorical; duration and distance
   always numeric; date and clock follow the recipe). For a family `F`:

   ```text
   P(s) = 0                                               if E(s) = 0
   P(s) = 100 * ( #{t in F : E(t) < E(s)} + 0.5 * #{t in F : E(t) = E(s)} ) / |F|
   ```

   The equal count includes `s` itself, so an unrivalled positive source gets 50.
   Points describe **relative standing**, not the percentage of information
   explained.
7. **Repeat on every block and add stability.** With block points `P_b(s)`:

   ```text
   A(s) = mean over b of P_b(s)            SD(s) = sample SD (ddof = 1) of P_b(s)
   S(s) = max(0, A(s) - λ · SD(s))         T(s)  = 0.5 · A(s) + 0.5 · S(s)
   ```

   `A` rewards strong association, `S` penalises sources whose standing swings
   between periods. Sources are ranked by `T` (higher first); exact ties break
   by source name. The result is the ranked list `r1, r2, …, r8`.

#### B. Notebook stage: write the policy

The notebook applies step A to the training sample for all twelve date × clock
encodings and writes `feature-selection-policy.json` next to its descriptive
evidence. The artifact (schema `configs/feature_selection_artifact.schema.json`)
contains:

| Field | Content |
| --- | --- |
| `artifact_version`, `policy` | Version and the exact scoring settings (blocks, seed, λ, equal 0.5/0.5 weights, method names) taken from [feature_selection_policy.json](configs/feature_selection_policy.json) |
| `compatibility` | The eight sources, the three classes and `feature_contract_sha256`, the fingerprint of `configs/flight_features.json` used |
| `provenance` | Input scope, sample size/seed, date range, evidence/input/source hashes |
| `exploratory_results` | Per-encoding scores and suggested top-k lists, for human inspection only |

The notebook's rankings are **never copied into training**; training consumes the
policy settings and compatibility contract, and recomputes the scores itself. The
artifact is written under `artifacts/`; to use it, review it and copy it to
`configs/training/policies/` (the shipped copy is
`configs/training/policies/feature-selection-policy.json`). Training never picks
"the newest export" automatically.

#### C. Training stage: fold-local feature-count search

When a configuration enables selection, every recipe keeps its original fixed-source
version and gains a **selector counterpart** (named `…/source-selection`). The
counterpart's processing order is: source selection → extraction/encoding →
scaling/projection (PCA/LDA still fitted on training rows only) → classifier.

For each seed and each chronological outer fold (outer training set `T`):

1. Split `T` into chronological expanding inner folds (`inner_folds`, three by
   default) and, **on each inner training split only**, run step A to get a ranking.
2. For every `k` in 1…8 and every hyperparameter setting `θ` (a single fixed
   setting when there is no grid), fit on the top-`k` sources of each inner
   training split and score macro-F1 on the inner validation block:

   ```text
   score(k, θ) = mean over inner folds f of macroF1_f( top-k sources, θ )
   (k*, θ*)    = the (k, θ) with the highest score
   ```

   Ties break by delay-warning precision, then severe recall, then fewer sources,
   then a deterministic candidate ID. A candidate that fails on any inner fold
   cannot win.
3. Rerun step A on all of `T`, keep its top-`k*` sources, fit with `θ*` and score the
   **untouched** outer validation fold. These outer scores, averaged over folds and
   seeds, rank recipes exactly like fixed ones.
4. For the family champion, repeat the search on all development rows and refit
   the final predictor. Q4 then compares the frozen finalists without any fitting,
   ranking or search.

The exported predictor stores the chosen sources inside its feature configuration,
and the report records the policy checksum, selected `k*`, sources, scores and
inner-fold curve (also logged to MLflow when tracking is enabled).

#### D. How configurations drive it

Every training JSON **must** declare `feature_selection`; a file that omits it is
rejected.

```json
{
  "feature_selection": {
    "enabled": true,
    "policy_path": "configs/training/policies/feature-selection-policy.json"
  },
  "resources": {
    "max_runs": 2400,
    "max_fits": 498073,
    "max_feature_selection_tests": 1320256
  }
}
```

| Setting | Effect |
| --- | --- |
| `enabled: false` | Fixed recipes only; no `policy_path` allowed; no policy argument in Delivery |
| `enabled: true` | Adds a selector counterpart for every recipe; `policy_path` is mandatory and must point to a valid, tracked artifact under `configs/training/` or `configs/training/policies/` |
| `drop_sources` | Must be empty: selection requires all eight sources and never restores an excluded one |
| Artifact checks | Eight sources, three classes, schema version and `feature_contract_sha256` must match the current `configs/flight_features.json`; a stale export after a feature-config change is rejected, so rerun the notebook |
| `max_runs` | Counts seed/procedure runs, including each selector counterpart |
| `max_fits` | Counts outer, inner, final-search and refit fits; the selector multiplies inner fits by 8 values of `k` times each grid setting |
| `max_feature_selection_tests` | Required when enabled: counts coordinate association tests, each scoring call costing `coordinates × B` tests |

A dry-run (`--dry-run`) prints the expanded procedure, fit and association-test
counts before any data is read; limits are never raised automatically. Rationale
for each rule: a configuration that always declares its choice cannot silently
fall back to hand-picked features, and a stale or mismatched export cannot be used
by accident.

## Configurations: models, features, projections, grids and seeds

### Runtime contract versus experiment matrix

[configs/flight_features.json](configs/flight_features.json) defines raw types/
aliases/availability, labels, request validation/limits and profile extraction.
Its source default is `categorical_robust`, with robust duration/distance
and unscaled categorical carrier/airports/date/departure/arrival hour/minute.
All eight legal source groups are included unless the selected training JSON
explicitly lists exclusions in `drop_sources`.

The default categorical/robust recipe expands those inputs as follows:

| Raw input | Logical features | Preprocessing |
| --- | --- | --- |
| `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST` | Carrier, origin, destination | One-hot encoding |
| `FL_DATE` | Month, day of month, day of week | One-hot encoding; year omitted |
| `CRS_DEP_TIME` | Departure hour and minute | One-hot encoding |
| `CRS_ARR_TIME` | Arrival hour and minute | One-hot encoding |
| `CRS_ELAPSED_TIME`, `DISTANCE` | Scheduled duration and distance | Robust scaling |

This is **eight raw inputs and twelve logical features** before the fitted
category vocabulary expands them into model columns. Arrival is the scheduled
clock in destination-local time, not an actual arrival or observed delay.

All shipped training JSONs (`delivery`, `baseline_delivery`, `unified_training`,
`all_models` and `logistic_feature_grid`) now retain all sources with
`drop_sources: []`. To omit a source, explicitly name it in the selected JSON,
for example `"drop_sources": ["CRS_ARR_TIME"]`. This removes every feature derived
from it. The shared engine does not impose an additional arrival exclusion.
Date/clock/scaler/projection alternatives still follow that JSON; the table above
describes the default fixed recipe, not every candidate in the broader grid.

A new fit/export is required after changing feature selection. The selected
predictor and matching exported configuration pass unchanged through MLflow,
the runtime build context and serving; editing source JSON cannot update an
existing fitted model. Historical seven-input freeze documentation is retained
as evidence and is superseded for the current source default.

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
  `["categorical"]`, scaler to `["robust"]`, and `drop_sources` to `[]`.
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
| [baseline_delivery.json](configs/training/baseline_delivery.json) | 3 date × 3 clock encodings × 5 projections, robust scaler, no grid search, three seeds, no notebook export, winner export | **676** |
| [delivery.json](configs/training/delivery.json) | Logistic C grid; four date × three clock encodings, four scalers, five projections, fixed and fold-local selected inputs (notebook export), five seeds, winner export | **498,073** |
| [unified_training.json](configs/training/unified_training.json) | Four families with nested grids (fixed plus selector counterparts), no export | **7,625** |
| [logistic_feature_grid.json](configs/training/logistic_feature_grid.json) |36 date/clock/scaler procedures plus selector counterparts, no projection/export | **23,400** |
| [all_models.json](configs/training/all_models.json) |14 families x 5 projection choices plus selector counterparts, fixed settings, export | **45,525** |

Every training JSON must declare `feature_selection.enabled`. Four shipped files
(`delivery`, `unified_training`, `logistic_feature_grid`, `all_models`) set it to
`true` with the pinned notebook export
`configs/training/policies/feature-selection-policy.json`, so every recipe also runs a
fold-local selector counterpart. `baseline_delivery.json` sets it to `false` for the
first stage (the export is used in the next phase). A file that omits the block is
rejected; `false` (with no `policy_path`) explicitly turns the export off.
Copy/edit a reviewed named file; do not treat a research example as Delivery-ready.
Validate/count before data reads:

```bash
python -m check_jsonschema --schemafile configs/training/schema.json \
  configs/training/baseline_delivery.json
python -m scripts.training.delivery \
  --training-config configs/training/baseline_delivery.json --dry-run
# Export-enabled files such as delivery.json also need the pinned policy:
#   --feature-selection-policy configs/training/policies/feature-selection-policy.json
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json --dry-run
```

`max_runs` counts seed/procedure pairs; `max_fits` includes outer/inner/final
search/refit for each finalist and is mandatory for search/Delivery. Q4 inference
adds time but not fits. Dense bounds do not cap total RSS; `max_seconds` checks
between fits and Q4 batches, not during native execution.
Start real commissioning with the bounded 676-fit file and measured capacity, not the entire matrix.
See [complete configuration instructions](docs/usage/1_CONFIGURATION.md).

The project baseline is [baseline_delivery.json](configs/training/baseline_delivery.json);
[delivery.json](configs/training/delivery.json) is the larger, export-enabled comparison
planned for the next stage. Both rank development macro-F1 within each family, compare frozen champions on
full eligible Q4, report delayed-flight warning precision (also the first
tie-break), keep the explicit no-minima policy and export one final winner.
See [baseline release instructions](docs/usage/6_BASELINE_DELIVERY.md) for exact
choices, workload and MLflow/Staging pinning. To select either for shared Delivery,
the separately authorized repository variable must point to that exact filename.
PR CI validates; **merge to develop and successful push CI** admit deployment,
not an unmerged PR. Both include scheduled arrival. `delivery.json` additionally uses
all four scalers and nested logistic `C:[0.1,1.0,10.0]` search; real VM capacity and completion
within the current 480-minute workflow limit for its 498,073 fits plus scoring remain unmeasured.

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

## Pipeline, configurations, variables and data splits

### From a merged PR to a registered model

| Step | What happens | Controlled by |
| --- | --- | --- |
| 1. CI | A PR to `develop` (and each push to it) runs tests, lint, types, schema validation of every `configs/training/*.json` file and image builds. Nothing is published. | [1_ci.yml](.github/workflows/1_ci.yml) |
| 2. Delivery preflight | After a successful push CI on `develop`, Delivery requires the variables below, checks that `LAIA_TRAINING_CONFIG` is a regular, non-symlink `configs/training/<name>.json`, that its `feature_selection.enabled` is a boolean and, **when enabled**, that `LAIA_FEATURE_SELECTION_POLICY` equals the file's `policy_path` exactly and that policy file is tracked in Git. When disabled the policy variable must be empty. | [2_delivery.yml](.github/workflows/2_delivery.yml) |
| 3. Isolated training context | Copies the code, `flight_features.json`, schemas, the selected JSON (as `configs/training/selected.json`) and, if enabled, only the pinned policy artifact into a temporary directory, then builds the pinned CPU image. | Workflow |
| 4. Dry-run | `scripts.training.delivery --dry-run` validates the file against the schema, the selection artifact and the budgets (`max_runs`, `max_fits`, `max_feature_selection_tests`) **before any data is read**. | `delivery_config`, `experiment_plan` |
| 5. Training | Acquires BTS archives, runs the nested evaluation below, selects one winner and writes the exact predictor, feature configuration and reports. | `run_experiments`, `train_delivery` |
| 6. Tracking | Logs the runs, policy checksum and selection evidence to MLflow and registers exactly the selected bundle. | `scripts.tracking.mlflow_tracking` |
| 7. Staging and Deployment | Staging verifies the image, configuration and model identity and approves that exact version; a push to `main` promotes the staged tree without retraining. | [3_staging.yml](.github/workflows/3_staging.yml), [4_deployment.yml](.github/workflows/4_deployment.yml) |

### Variables and settings

| Name | Kind | Meaning |
| --- | --- | --- |
| `LAIA_TRAINING_CONFIG` | Actions variable | The one training JSON Delivery runs, e.g. `configs/training/baseline_delivery.json`. There is no default; an unset value stops the run. |
| `LAIA_FEATURE_SELECTION_POLICY` | Actions variable | Must equal the selected file's `feature_selection.policy_path` when selection is enabled, and be empty when it is disabled. |
| `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT_NAME`, `MLFLOW_MODEL_NAME` | Actions variables | Tracking endpoint, experiment and registered-model names. |
| `MLFLOW_TRACKING_USERNAME`, `MLFLOW_TRACKING_PASSWORD` | Actions secrets | Tracking authentication; never baked into images. |
| `LAIA_SOURCE_SHA`, `LAIA_RELEASE_ID` | Supplied by the workflow | Exact tested source commit and the run-specific release identity bound to the registered version. |
| `TRAIN_CPUS`, `TRAIN_MEMORY`, workflow `timeout-minutes` | Workflow constants | 4 CPUs, 4 GiB and 480 minutes: ceilings, not evidence of headroom. |
| `LAIA_NOTEBOOK_INPUTS`, `LAIA_NOTEBOOK_SAMPLE_LIMIT`, `LAIA_NOTEBOOK_SEED`, `LAIA_NOTEBOOK_OUTPUT_DIR` | Local environment | Notebook input subset, sample cap (default 2,000), sampling seed (42) and output directory. |

Within a training JSON, `models`, `features`, `representations`, `validation`,
`selection`, `resources`, `export_models` and `feature_selection` define the
experiment (see [Configurations](#configurations-models-features-projections-grids-and-seeds)).
Changing the model list, seeds or encodings in a file does not change whether the
notebook export is used; only `feature_selection.enabled` does.

### What is training, validation and selection data

| Data | Period | Used for |
| --- | --- | --- |
| Notebook sample | 2022 training archives; reservoir sample of up to 2,000 eligible flights | Descriptive evidence and the policy artifact's exploratory rankings only |
| Development | January 2022 – September 2023 (up to 10,000 retained flights per configured split and seed) | Outer training and validation folds, inner tuning folds, final search/refit |
| Q4 | October – December 2023, all eligible flights | Comparing frozen finalists to choose the winner. It is **selection/validation data, not an independent test**, because it determines what is deployed. |

Splits are always chronological and use whole dates; there is no random split.

```text
Development dates sorted and cut into n+1 = 6 blocks:  [B1][B2][B3][B4][B5][B6]
Outer fold k (k = 1..5):   train = B1..Bk            validation = B(k+1)
Inner folds (inside each outer training set, same rule with inner_folds = 3):
                           the outer training dates are cut into 4 blocks;
                           train = blocks 1..j, validation = block j+1  (j = 1..3)
```

1. **Evaluation.** For each seed and recipe, fit on each outer training set and
   score the untouched outer validation block. A recipe qualifies only if every
   seed and fold completed. Recipes are ranked by mean **macro-F1**; ties break by
   delayed-flight warning precision, then severe-delay recall, then name:

   ```text
   macro-F1 = (F1_on_time + F1_moderate + F1_severe) / 3
   delay precision = (moderate or severe predicted AND actually delayed)
                     / (all predicted moderate or severe)
   ```

2. **Tuning (only when enabled).** A grid search or the selector's top-k search
   runs on the **inner** folds of an outer training set, never on its outer
   validation block. Everything fitted (category vocabularies, scalers, PCA/LDA,
   source scores, classifier) sees training rows only.
3. **Champion and refit.** The best qualifying recipe of each model family is
   re-searched and refit on development rows only, with the declared final seed.
4. **Q4 selection.** Every family's frozen champion predicts the full Q4 population;
   the highest Q4 macro-F1 wins (delay precision, severe recall and name as ties).
   Q4 is never used to fit, tune, rank sources or pick `k`.
5. **Export.** The winner's predictor, feature configuration and report are
   packaged unchanged and registered as one version; Staging and Deployment reuse
   those exact bytes.

With the baseline (`baseline_delivery.json`) the whole path runs for one family and
45 fixed recipes; with `delivery.json` the same path additionally runs the selector
counterparts and, per model, the `C` search. Adding models or features in the next
stage reuses this pipeline unchanged; only the configuration file and its budgets
change.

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

The response has shape `{"classifications":["on_time"]}` and preserves input order
and count, including repeats.
Date is ISO, HHMM 800 means 08:00, duration minutes, distance miles. Arrival-enabled
profiles also require scheduled `CRS_ARR_TIME`; loaded `/openapi.json` is authority.
The JSON object requires an `instances` array and accepts optional `request_id` and
`mode`. Other top-level fields are ignored. `mode` records `live` or `sandbox` when
provided and defaults to `manual`. The limits are 2,000 rows and an 8 MiB body.

### Extra fields, required fields and batch errors

Required fields come from the **loaded predictor's configuration**, not every
column present in a BTS record. Current defaults set `extra_fields: "ignore"`:

| Flight object inside `instances` | Result |
| --- | --- |
| Contains all required inputs plus additional fields | Extra fields are accepted and discarded before prediction; only configured features enter the estimator. |
| Omits a source explicitly excluded by the fitted recipe | Accepted; that source is not required. Supplying it also does not make it a predictor. |
| Omits a required source or supplies an invalid value | That row receives `on_time` as its fallback classification. |
| Supplies multiple aliases for a required source or is not an object | That row receives `on_time` as its fallback classification. |

Adding unrelated columns never compensates for a missing required input. Accepted
outcome fields such as `ARR_DELAY` are discarded, not learned or used at inference.
Optional scheduled-flight identity metadata may separately support monitoring
label matching; it does not enter the model's predictor features.

`/classify` returns HTTP 400 for malformed JSON or an invalid request envelope,
including an `instances` array beyond the row limit. A wrong content type returns
415, an oversized body returns 413 and a persistence failure returns 503 when
monitoring is enabled. `/health` returns 200 when ready and 503 when the model or
monitoring storage is unavailable. A process started without a model stays unready.
Optional `--config` must match the embedded model config; omit it to use that config.

The evaluator sends `POST /labels` with `request_id`, `mode`, and parallel `labels`
and `outcomes` arrays in the original instance order. Monitoring matches by mode,
request ID and row position, then forwards outcomes to the central ledger. A valid
callback returns HTTP 200 with processing counts. See the [monitoring guide](docs/monitoring/1_LOCAL_MONITORING.md#receive-leaderboard-labels).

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
Current training limits 4 CPU/4GiB/256pids/480 workflow minutes are ceilings, not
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
VM2 production readiness and the successful release rerun are verified as
specified above. The recorded shipper image was updated separately after a
package-layout mismatch; this does not prove VM3 runs the latest source.
Drift windows/reference, delayed-label ingestion, host alerts, notification and
restore acceptance must be assessed against the recorded operational evidence.
See [monitoring architecture](docs/monitoring/0_ARCHITECTURE.md) and
[open findings](docs/memory/OPEN_FINDINGS.md).

## Validation and troubleshooting

Latest retained local acceptance on **8 November 2026**, after the arrival-default
correction: **731 tests passed, 21 opt-in tests skipped**. Whole-repository Ruff,
mypy (51 source files), feature JSON schema validation and the bounded Delivery
dry-run passed (at that time `baseline_delivery.json` planned 26 fixed-only fits; it now plans 676 for a different encoding/projection lane without the selector). These checks used synthetic
fixtures and local services, not a new real BTS training run or production release.

Regression coverage follows no exclusion and each of the eight individual source
exclusions through training, exact-model export, runtime-context packaging and
API prediction. In the leaderboard API, a missing required arrival time triggers
the row fallback. An explicitly dropped arrival field is ignored if supplied. A subsequent focused
check of extra/missing fields and the excluded-arrival path passed **all four
tests**. The local fixture generator and static OpenAPI snapshot now include
scheduled arrival. This README-only reconciliation did not rerun the suite.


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
