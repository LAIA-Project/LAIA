# LAIA - Group 6

End-to-end MLOps project for **flight arrival-delay severity**, Advanced
Artificial Intelligence Laboratory 2026-2027.

| Student | Student number | Class |
| --- | --- | --- |
| José Nuno Monsanto | 2006124316 | PL3 |
| André Silva | 2020228054 | PL2 |
| Bruno Su Du | 2022227171 | PL2 |
| Miguel Santos | 2024129272 | PL2 |

## Notebook training and VM testing

The notebook selects features per model on 2022 flights and validates each finalist on January-September 2023. The release carries a frozen predictor and its effective feature configuration for every model and seed. Only the development VM reads the real October-December 2023 (Q4) test population. MLflow records every finalist and registers the winning predictor. The staging and production services use the same image digest.

Start with [the experiment configuration](configs/training/notebook.json), [the notebook](notebooks/01_flight_feature_analysis.ipynb) and [the configuration guide below](#configuring-models-features-and-seeds).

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
- [Notebook execution and exports](#notebook-execution-and-exports)
- [Configuring models, features and seeds](#configuring-models-features-and-seeds)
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

The checked-in experiment compares logistic regression and a decision tree. Each family gets three raw-feature subsets crossed with two date encodings and two clock encodings. The five seeds 42-46 yield 120 recipe/seed evaluations. Five chronological folds per evaluation and ten final fits give 610 fits for the default experiment. Real model scores come from a specific run and dataset.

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
    Local[Notebook: train and validate] --> Bundle[Manifest and frozen pipelines]
    Bundle --> CI[PR to develop: verify configurations and hashes]
    CI -->|review and merge| VM1[VM1 Delivery: Q4 inference for every seed]
    VM1 --> MLflow[MLflow: model runs and winner version]
    VM1 --> GHCR[GHCR: immutable serving image]
    GHCR --> Stage[VM1 Staging: verify and serve winner]
    Stage -->|reviewed merge to main| Prod[VM2: deploy matching staged digest]
    Prod --> Monitor[VM3: delayed-label monitoring]
```

## Python execution flow

The notebook calls `local_plan` and `export_finalists` in [local_finalists.py](scripts/training/local_finalists.py). [Configuration expansion](laia_flights/training/configuration.py) builds each recipe from the declared raw sources, encodings, scaler, projection and classifier. The same [contract checker](scripts/training/finalist_contract.py) runs in PR CI and before VM inference. [VM Delivery](scripts/training/frozen_delivery.py) evaluates the frozen artifacts, logs the results and registers the winner.

At inference:

```text
Docker CMD -> flight_app.main -> joblib.load(trusted full predictor)
  -> serving.api.create_app(predictor, optional matching config)
  -> POST /classify -> features.normalize_record (each row)
  -> valid rows in batches -> FlightPredictor.predict -> features.feature_rows -> fitted estimator.predict
  -> ordered {"classifications": [...]} with on_time for invalid rows
  -> optional after_request -> MonitoringStore.record_request
```

The loaded feature configuration defines the predictor inputs. Leaderboard request limits and row fallback follow the serving API contract below.

## Docker images and deployed artifacts

Delivery packages the exact winning predictor and its matching feature JSON into the runtime-only image. The release manifest binds the source tree, predictor hash, configuration hash, MLflow version and GHCR digest. Staging on VM1 and production on VM2 verify those identities. Production monitoring uses its separately managed image and persistent spool.

## Current state and evidence

The release path has been exercised locally with synthetic flight records and an isolated MLflow registry. For operational evidence about earlier releases see [project state](docs/memory/PROJECT_STATE.md) and the dated production checks above. The project includes the batch API, delayed-label monitoring and airline/origin reporting. DVC remains unimplemented.

## Architecture and file ownership

| Path | Responsibility |
| --- | --- |
| `configs/flight_features.json` | Legal input definitions, labels and temporal boundaries |
| `configs/training/notebook.json` | Model families, raw-feature subsets, transforms, seeds and experiment limits |
| `notebooks/`, `laia_flights/`, `scripts/training/` | Exploration, local fitting, frozen export, contract checks and VM test entry point |
| `scripts/tracking/`, `scripts/deployment/`, `.github/workflows/` | MLflow, release provenance and deployment |
| `laia_flights/serving/`, `deploy/monitoring/`, `tests/` | Inference service, monitoring and verification |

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

List the raw inputs for each model comparison in `features.source_sets`. Each fitted pipeline carries the features derived from its own included sources.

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
python -m scripts.data.download_bts --output data/raw/bts --workers 2
```

The default fetches the 21 development months, January 2022 through September 2023. VM Delivery explicitly requests October, November and December 2023. It discovers official links, verifies archive/schema/partition
and stored hashes, retains ZIPs/full columns and writes a local manifest.
Data/artifacts remain ignored, not committed. See
[data and training](docs/usage/2_FEATURES_AND_TRAINING.md).

## Notebook execution and exports

Install the development dependencies, acquire the 21 development months and run the notebook cells in order. The exploratory sections use 2022 rows and the first configured seed. The training section expands the declared feature recipes for every model and seed. Its output directory contains:

| File | Contents |
| --- | --- |
| `finalists/training.json` | Training-fold results per recipe and seed |
| `finalists/validation.json` | Selected recipe and local validation scores per family and seed |
| `finalists/manifest.json` | Full experiment, data and feature-contract fingerprints, fitted configurations and hashes of all finalists |
| `finalists/blobs/<sha256>` | One frozen predictor per model and seed, including the fitted feature transforms |

Place the exported manifest and its matching `blobs/` under `configs/finalists/` in the release PR. Commit the blobs as ordinary Git files: the CI and Delivery checkouts do not fetch Git LFS objects (`lfs: false`), and a notebook bundle is well under 1 MB. Review their origin: only trusted model bundles may be loaded by the VM. A change to the experiment requires a fresh matching export.

## Configuring models, features and seeds

Edit [notebook.json](configs/training/notebook.json). [schema.json](configs/training/schema.json) defines accepted values. This same JSON travels inside the manifest. PR CI and VM1 compare it with the file in the checked-out commit and verify each recipe, hyperparameter set, seed, effective feature contract and predictor checksum.

| JSON setting | What to change |
| --- | --- |
| `models` | List the model families to compare. Each accepts `name`, `parameters` and optional `search.param_grid` for internal tuning. |
| `features.source_sets` | Each inner list is one complete set of **included** raw fields. For example, `[["DISTANCE"], ["DISTANCE", "CRS_ELAPSED_TIME"]]` compares distance alone with distance plus scheduled flight duration. Every family sees the same declared alternatives. |
| `features.date_encodings`, `clock_encodings`, `numeric_scalers`, `representations` | Cross the raw subsets with the selected transformations. Use empty `features.drop_sources` and disabled automatic feature selection with explicit source sets. |
| `validation.seeds` | List at least five distinct integers. Non-consecutive values work. The same ordered list controls sampling, stochastic fitting, local validation and the frozen pipelines tested on VM1. The first seed supplies the deployment artifact of the winning family. |
| `validation.max_per_split`, `resources`, `selection.minimum` | Set sample caps for local development, fit/resource limits and optional minimum validation scores. The notebook displays the fit budget before training. |

Validate edits from the repository root:

```bash
python -m check_jsonschema --schemafile configs/training/schema.json configs/training/notebook.json
```

The other training JSONs document historical or standalone experiments. The active Delivery workflow uses the committed notebook configuration.

## Training, ranking and one final model

| Stage | Period and population | Decision |
| --- | --- | --- |
| Local training | 2022, expanding whole-date folds on the sample of each seed | Fit feature transforms inside each training fold. Choose one complete recipe per family by mean macro-F1 across folds and seeds. Optional hyperparameter searches use inner folds. |
| Local validation | January-September 2023, sample for each original seed | Evaluate the selected recipe fitted on 2022 for each seed. Apply configured validation minima and freeze the exact bytes. |
| VM1 test | All eligible flights in October-December 2023, one common population for every finalist | Run inference for each model/seed. Rank families by mean Q4 macro-F1, then delay precision, severe recall and model name. |

The first configured seed is fixed before Q4. No model, transform or threshold is fitted on VM1. Q4 selects the winning family, so its reported scores are selection evidence.

## Pipeline, configurations, variables and data splits

1. **PR targeting develop:** hosted CI runs the software tests on fixtures and checks `configs/finalists/manifest.json` against the declared experiment and artifact hashes. The contract job reads JSON and hashes the bytes; it does not deserialize predictors or fetch BTS data.
2. **Reviewed merge to develop:** successful push CI triggers Delivery on the self-hosted VM1 runner. It downloads only the three Q4 archives, checks the manifest again and evaluates every frozen pipeline. Missing or inconsistent configuration or artifacts stop the release.
3. **Staging:** the service on VM1 loads the published image by digest. Staging verifies the predictor and feature hashes, performs smoke and readiness checks, and approves the registered MLflow version.
4. **Reviewed merge to main:** production finds the successful staged release with the same source tree and deploys its digest to VM2.

Delivery and Staging use `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT_NAME`, `MLFLOW_MODEL_NAME` and the configured authentication secrets as applicable. Experiment settings are versioned in Git. See [CI](.github/workflows/1_ci.yml), [Delivery](.github/workflows/2_delivery.yml), [Staging](.github/workflows/3_staging.yml) and [Deployment](.github/workflows/4_deployment.yml).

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

Search the configured experiment by release ID. Each tested family has its own run with the model name, selected recipe, deployment seed and winner tag. The metrics `q4_seed_<seed>.<metric>` and `q4_mean.<metric>` expose individual and aggregate results. The `q4/<model>-q4.json` artifact contains the effective model and feature configurations, seed-specific results, population counts and subgroup metrics. All families must finish logging before the winner is registered.

The registered version refers to the exact predictor for the first declared seed of the winning family. Its model artifacts include the predictor, feature JSON and release report. The winner's `test.macro_f1` records that single deployable predictor's score for comparisons with production. Staging and production use the registered version and the matching image digest.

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

Install both `requirements-flight-dev.txt` and `requirements-tracking.txt` to exercise the MLflow integration test. From the project root run:

```bash
python -m pytest -q tests/training/test_notebook_finalists.py tests/deployment/test_workflow_policies.py
python -m pytest -q
python -m ruff check .
python -m mypy
```

The local verification on 24 November 2026 completed with 757 passing tests, 23 skips and three QDA warnings. The integration tests use synthetic dates, alternative feature sets, non-consecutive seeds and a temporary MLflow registry. A manifest mismatch signals a stale export or a different checked-in experiment. A checksum failure identifies a missing, incomplete or modified blob. Real Q4 archives are accessed only by the VM release workflow.

Leaderboard coverage also checks the row-level fallback for missing required inputs, ordered batch responses and matching delayed outcomes through `POST /labels`.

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
| DVC future context | Planned DVC documentation |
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
