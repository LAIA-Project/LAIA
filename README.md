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

The notebook selects encoding and imbalance recipes per model on 2022 flights and validates each finalist on January-September 2023. The release carries a frozen predictor and its effective feature configuration for every model and seed. Only the development VM reads the real October-December 2023 (Q4) test population. MLflow records every finalist and registers the winning predictor. The staging and production services use the same image digest.

Start with [the compact experiment](configs/training/compact.json), [the notebook](notebooks/01_flight_feature_analysis.ipynb) and [the compact-search guide](docs/model-development/COMPACT_SEARCH.md). The current local study keeps all predictor quantities, compares **48 encoding recipes × three imbalance policies** for forest, XGBoost and LightGBM on two chronological 2022 windows, then searches a small grid for the best two pairs per family. Its CPU cap is **975 fits**, including five final seed refits per model. The notebook keeps descriptive feature statistics and training-only PCA/LDA diagnostics; projections do not enter these predictors. Frozen release files are unchanged until a matching export is reviewed.

**Next opt-in study (7 December):** [temporal-large.json](configs/training/temporal-large.json)
extends the compact protocol to four expanding 2022 windows, all three policies
and three encoding-diverse finalists per family. It adds five-seed learning
curves at **50k/100k/200k** nominal training rows; **200k is designated for export
in advance**. CPU bound: **2,061 fits**, plus 45 validation evaluations.
See [the rationale, safeguards and run instructions](docs/model-development/TEMPORAL_LARGE_SEARCH.md).
The user-run study now has verified local results: all 45 final fits/evaluations
are saved and both bundles pass verification after an authorized aggregate-only
export repair, without retraining. See [results and repair provenance](docs/model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair).
The notebook default and both historical runs remain unchanged.

## Contents

- [Production access for evaluation](#production-access-for-evaluation)
- [Project baseline](#project-baseline)
- [How the study evolved](#how-the-feature-and-model-study-evolved)
- [Completed compact study](#completed-compact-study--6-december-2026)
- [Next temporal and larger-sample study](#next-temporal-and-larger-sample-study--7-december-2026)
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

The historical release configuration in `configs/training/notebook.json` compares logistic regression and a decision tree: 24 complete recipes × five seeds × five chronological folds, plus ten final fits, gives **610 fits**. It remains available for compatibility with the earlier frozen release; the current local experiment selects forest, XGBoost and LightGBM. Source and configuration changes do not replace deployed artifacts automatically.

## How the feature and model study evolved

1. **Flight baseline and exploratory notebook.** We established the three arrival-delay labels, pre-departure input contract, chronological 2022 development / January–September 2023 validation / Q4 VM boundary, and a categorical/robust baseline. Earlier notebooks compared date/clock encodings and representations: the documented October study had 72 configurations; November studies used 36 encoding/scaling candidates, chronological folds, conditional ablations and a later 10,000-row/five-seed repeat. Small margins and large fold variability prevented treating the exploratory ranking as proof of the best recipe. The [baseline study](docs/feature-engineering/7_BASELINE_FEATURE_STUDY.md) and [five-seed report](docs/feature-engineering/8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md) retain their actual results and limitations. Some historical Q4 analysis predates this study; those observations are not a pristine encoding-selection dataset.

2. **Ranked top-k source selection and the larger ablation ambition.** The old method ranked eight raw-source groups using fold-local association/stability evidence and tested ranked prefixes, top-1 through top-8, jointly with model settings. It could miss useful interactions between individually weak variables. Eight prefixes alone are not computationally infeasible; the expensive part was multiplying recipes, folds, seeds and inner parameter searches. The subsequent attempt to cover all derived-feature combinations was much larger: 28 encoding candidates yielded **591,871 compatible nonempty subsets**, crossed with none/PCA/LDA alternatives, model settings and seeds. The [joint-search design](docs/model-development/DERIVED_FEATURE_ABLATIONS.md) removed repeated nested grids; caching, resumability and bounded parallel/GPU support followed. Even then, conditional measured-throughput extrapolations put the complete study in years, with excessive report/catalog memory. We did not run that full exhaustive study. Top-k scoring was retired from the notebook; violin plots, Kruskal–Wallis H, Cramér’s V, Spearman correlation, encoding and subgroup analysis remain descriptive evidence.

3. **Bounded derived-feature/PCA/LDA study.** The [staged implementation](docs/model-development/STAGED_SEARCH.md) sampled 500 subset/projection pairs per family, screened on 2,000 rows, promoted survivors to three chronological folds on a 10,000-row reservoir, tuned parameters, tried local changes and confirmed candidates before five final seeds. The completed [21-archive run](docs/model-development/experiments/2026-12-06-staged/REPORT.md) made **4,200 fits in 31m 10s**, with peak summed RSS **2.81 GiB**. It retained 15 models and exported three local VM candidates; it was not exhaustive over all subsets or trained on all raw flights.

4. **Why those candidates were held locally.** [Exact frozen-model diagnostics](docs/model-development/experiments/2026-12-06-staged/ANALYSIS.md) reproduced selected validation macro-F1 of **0.3417 / 0.3363 / 0.3370** for RF/XGBoost/LightGBM, with severe recall only **4.11% / 3.58% / 3.71%**. Training macro-F1 was **0.9998 / 0.6825 / 0.7157**, showing end-to-end overfitting. All winners used LDA-all, reducing **680 / 353 / 394 encoded columns to two axes**. No unprojected recipe survived initial promotion; all 15 tuning parents were LDA-all. A few late unprojected rechecks inherited parameters tuned under LDA, so they were not a fair separately tuned comparison. The initial screen actually fitted only 996 flights, including **69 severe examples**; final training had only **733 severe examples** and no class weighting. About 88–89% of severe validation flights were called on time. Small minority support, unweighted learning, high capacity and representation/search concentration are plausible contributors; the measurements do **not** isolate imbalance as the sole cause or prove that PCA/LDA are intrinsically unsuitable.

5. **Current compact design: retain information, compare encodings and imbalance policies.** We now retain carrier, origin, destination, duration, distance, calendar components and both scheduled clocks in every candidate. We compare **48 grouped encoding recipes** (three calendar styles × four departure-clock styles × four arrival-clock styles), with **natural/unweighted, natural/class-weighted and unique class-balanced/unweighted** training. Two fixed 2022 seasonal windows fit up to **10,000 actual training rows each**, with natural holdouts. The top two encoding/policy pairs per family get eight regularization settings. One winner per family is refitted for seeds 42–46 on at most **50,000** eligible 2022 records (49,998 for exact three-class balance), then evaluated on one natural 2023 validation sample. Total cap: **975 CPU fits**, plus 15 validation inference evaluations. This trades mixed-encoding/seasonal coverage for speed; it is not an exhaustive or globally optimal search.

6. **Broader temporal evidence and a larger-sample learning curve.** Following
   the completed compact results, José Nuno Monsanto authorized the
   [all-policy temporal-large study](docs/model-development/TEMPORAL_LARGE_SEARCH.md).
   Four expanding 2022 windows replace two seasonal windows only in this new
   opt-in preset; per-window caps remain 10k training/5k natural holdout.
   Three distinct encoding recipes per family advance with their screened
   policies to eight-setting grids; screened baselines remain eligible.
   Freeze recipes on 2022 scores, then compare 50k/100k/200k nominal training
   sizes with five seeds each. This tests temporal robustness, bounded
   encoding–parameter interactions and data-growth sensitivity separately from
   choosing an operating threshold. It does not prove optimal encodings, remove
   overfitting or guarantee improved severe precision.

**Why year and projections are excluded now.** Year is constant in 2022 training, so it cannot learn a predictive year effect for 2023; it was already absent from the active derived-ablation catalog, although legacy profiles include it. Its removal is justified by the training domain, not by an isolated measured score gain. We retain `FL_DATE` for chronology and derivation. PCA/LDA are removed from the current training search to preserve the original encoded information and avoid the observed early concentration/two-axis bottleneck. PCA did not win the previous study; that is not proof that it is always harmful. Both remain notebook-only, training-period diagnostics for the current study. Class-balanced and weighted fits are evaluated empirically rather than assumed to cure overfitting; validation/test retain real prevalence, and actual supports, matrices and probability metrics are saved.

The compact implementation is locally testable and resumable; **the first full compact BTS run has now completed (results below)**. The earlier 45–90 minute three-policy allowance was a planning estimate; the observed completed journal interval was 27m46s. Existing baseline, exhaustive and staged configurations/results are historical references, not the current notebook default. See [the executable protocol, grid values, fit accounting and handoff](docs/model-development/COMPACT_SEARCH.md).

## Completed compact study — 6 December 2026

The user-run compact experiment completed and both the full and selected-only bundles passed contract/hash verification. These are **means over five final seeds on the same naturally imbalanced 10,000-flight 2023 validation sample** (7,793 on-time, 1,452 moderate, 755 severe):

| Model | Staged → compact macro-F1 | Absolute gain | Staged → compact severe recall | Gain (percentage points) |
| --- | ---: | ---: | ---: | ---: |
| forest | 0.3399 → 0.3704 | +0.0305 | 4.03% → 49.22% | +45.19 |
| xgboost | 0.3363 → 0.3794 | +0.0431 | 3.58% → 40.66% | +37.09 |
| lightgbm | 0.3370 → 0.3741 | +0.0371 | 3.71% → 39.07% | +35.36 |

**Actual selected candidates:** RF seed 43 scores 0.371433 macro-F1 / 49.01% severe recall; XGBoost seed 42 scores 0.379397 / 40.66%; LightGBM seed 42 scores 0.374122 / 39.07%. RF uses unique class-balanced training (49,998 rows, 16,666/class); the boosters use fold-local class weighting on 50,000 natural rows (3,464 severe). All predictor quantities are retained without PCA/LDA. XGBoost leads macro-F1; RF leads severe recall. All 15 artifacts are retained locally and exactly three frozen candidates are available for VM review.

**The trade-off matters:** selected severe precision remains 11.69–12.06%, so approximately 88% of severe alerts are not severe. Overall accuracy fell from 73.04–74.38% to 50.77–52.72%; any-delay recall rose to 62.89–67.65% while any-delay precision stayed near 29–30%. Severe average precision improved from ~0.094–0.099 to ~0.132 (prevalence 0.0755), showing some ranking improvement, but discrimination/calibration are still limited. This is improved minority detection, not an approved production operating point or proof that overfitting is eliminated.

The ledger records **975 fits**, 15 validation inference evaluations and **27m46s journal elapsed**, versus 4,200 fits and 31m08s previous journal elapsed (old external wall monitor 31m10s). Thus fit count fell 76.8% but observed journal time only 10.8%; archive scanning, larger final samples and other overhead remain. No compact peak-RSS measurement was collected. The earlier 45–90min allowance was a planning estimate, not the measured result.

Archive contents, validation sampler/seed/cap, feature contract and library versions match. Predictor sets, projections, training populations, weighting, windows and regularization changed together, so gains cannot be attributed to removing LDA or handling imbalance alone. Five-seed SD reflects classifier randomness, not data/temporal uncertainty; the boosters' identical seed scores do not establish zero uncertainty. Validation has been inspected repeatedly and selects seed artifacts; Q4 was not evaluated in this comparison. No VM transfer, MLflow publication, commit or push occurred.

See the [completed report and both comparison bases](docs/model-development/experiments/2026-12-06-compact/REPORT.md), [machine-readable comparison](docs/model-development/experiments/2026-12-06-compact/comparison.json) and [all seed scores](docs/model-development/experiments/2026-12-06-compact/per-seed.csv). Source artifacts remain under `artifacts/compact-full-2026-12-06`; the verified transfer directory is `vm-candidates/db48515ba8d48e36d6824b0881114ad6c3756530a6161883a5fbd91e64a0a67f/` within that run. It has not been transferred.

## Next temporal and larger-sample study — 7 December 2026

The completed study's severe precision of about 12%, modest severe average
precision and limited two-window coverage motivate a better-controlled
investigation—not merely a larger grid. The new
[preset](configs/training/temporal-large.json) screens all 48 encodings and
three policies on four expanding windows, tunes three encoding-diverse
finalists/family, then freezes one recipe/family before reading 2023 outcomes.
It keeps the eight-setting regularization grid rather than multiplying many
new dimensions before temporal evidence justifies them.

Fit accounting: **1,728 screening + 288 tuning + 45 final fits = 2,061**.
The 45 fits are three families × five seeds × three nominal training sizes
(50k/100k/200k; balanced maxima 49,998/99,999/199,998).
The same natural 10k 2023 validation sample evaluates every size. The 200k
size is prespecified for export: fifteen full seed artifacts and three selected
VM candidates; smaller-size models/results remain local diagnostics.
2023 does not choose the training size, encoding or hyperparameters.

### How search differs from final training

**Search chooses the recipe; final training measures that frozen recipe at
larger sample sizes.** For each encoding/policy/parameter candidate, fit four
fresh pipelines: Jan 1–Apr 15 → Apr 16–30, Jan 1–Jul 15 → Jul 16–31,
Jan 1–Oct 15 → Oct 16–31, and Jan 1–Dec 15 → Dec 16–31, all in 2022.
Each fit uses 10,000 natural training rows (9,999 for balanced training) and
5,000 natural holdout rows. Preprocessing and weights learn only from that
fit's training rows. Rank candidates by the **arithmetic mean of the four
holdout macro-F1 scores**, not pooled predictions over the 20,000 holdout rows.

The date ranges expand, but independently sampled search populations are
**not guaranteed to be nested**. Models do not continue from an earlier window.
An earlier holdout date may become eligible training data in a later window;
each fit still trains strictly before its own holdout.

After freezing one recipe per family, use samples from **all of 2022**,
including earlier search-holdout dates. Final rows are nested within policy:
**50k is contained in 100k, which is contained in 200k**. Fit five fresh
pipelines at each size with seeds 42–46, keeping rows fixed across those seeds;
evaluate all 45 on the same natural 10k Jan–Sep 2023 sample. There is no
warm-start from 50k to 100k to 200k, and **no repeat grid search at larger
sizes**. Encodings/policy/parameters remain frozen, so this is a learning
curve for the selected recipe, not proof it is optimal at every size.
See the [step-by-step guide](docs/model-development/TEMPORAL_LARGE_SEARCH.md#how-the-search-fits-run)
and [actual populations and results](docs/model-development/experiments/2026-12-07-temporal-large/REPORT.md).

Four overlapping temporal folds and five classifier seeds do not provide an
independent final test. The 2023 validation has already informed study redesign;
Q4 remains outside local tuning. This larger-sample study does not introduce
calibration, alert-threshold tuning or new predictors. Any measured comparison
must report severe precision/recall, AP, probability metrics and support as well
as macro-F1, and avoid single-factor causal claims.

Reserve approximately **1–2 hours**, potentially longer, on the previously
benchmarked local CPU setup. This remains an extrapolation from the 27m46s
compact journal, not a measured new runtime; larger refits and shared-machine
resource contention can dominate.

**Measured follow-up:** the user-run output
[temporal-large-2026-12-07](artifacts/temporal-large-2026-12-07) contains all
three sizes and verified full/selected-only bundles. Five-seed 200k macro-F1
is **0.3735 RF / 0.3773 XGBoost / 0.3863 LightGBM**; severe precision remains
**11.66% / 11.96% / 12.67%**. XGBoost's 100k score (0.3801) exceeds its 200k
score, so larger training samples are not uniformly better. Export remains
the predesignated 200k size, not the validation-best size.
See [all sizes and the transparent export repair](docs/model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair).
The earlier runtime estimate above is retained as planning history.

```bash
. .venv/bin/activate
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json --dry-run
export LAIA_NOTEBOOK_EXPERIMENT=configs/training/temporal-large.json
export LAIA_NOTEBOOK_OUTPUT_DIR=artifacts/temporal-large-study
```

Then run the notebook training/export cells with the complete verified
development-only manifest, or follow the
[explicit-input CLI and resume instructions](docs/model-development/TEMPORAL_LARGE_SEARCH.md#run-commands).
Use a new output directory; preserve both earlier completed runs.
Implementation/test evidence is not evidence that this real-flight experiment
has completed or that any candidate is approved for release.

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
    CI -->|review and merge| VM1[VM1 Delivery: Q4 inference for frozen candidates]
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

For legacy source-group comparisons, list raw inputs in `features.source_sets`.
For exhaustive feature-level ablations, use `features.derived_ablation` with no
source sets or raw exclusions. Candidate features are derived first; compatible
subsets keep at most one encoding of each quantity. Each fitted pipeline carries
its exact selected feature definitions and learned transformations.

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
| `finalists/checkpoint.sqlite3`, `run_state.json`, `run.lock`, `staging/` | Local joint-search continuation journal, invocation status, writer lock and temporary refits; preserve SQLite companion files with the run |
| `finalists/vm-candidates/index.json`, `vm-candidates/<bundle-id>/` | Selected-only transfer manifest, three candidate weights and all-seed audit metadata; the full run retains all fifteen weights |
| `finalists/execution.json` | Admitted resources, device choices, worker concurrency and cache counter deltas for bounded execution |
| `finalists/cache.json` | Cache hit/miss/eviction and payload-size counters when run-scoped caching is enabled |
| `finalists/learning_curve.json`, `finalists/diagnostics/learning_curve/models/` | Temporal-large only: all-size metrics/provenance and thirty smaller-size diagnostic model members; only the fifteen 200k members enter the main frozen bundle |

Adopt a trusted exported bundle through a release PR. The default reviewed
manifest is `configs/finalists/manifest.json`; repository variable
**`LAIA_FINALIST_MANIFEST`** can select another repository-relative manifest
in the tested checkout. CI and Delivery use the same input and its embedded
experiment: no fixed family list, seed or notebook preset is imposed.
Commit the bundle as ordinary Git files, not Git LFS pointers (`lfs: false`).
Larger tree/booster bundles are not necessarily small; verify ordinary-Git file
limits before adopting one.

Keep the manifest, `blobs/` and required audit files together. Prefer the
exporter's selected-only directory for compact/staged/temporal studies:
`validation.json` and `selection.json` retain every seed's audit while only the
selected weights travel. A full temporal bundle additionally needs its
`learning_curve.json` and referenced diagnostic artifacts for verification.
Delivery validates the complete source before staging only selected candidates;
legacy bundles keep their all-seed behavior. It copies exact bytes and writes
the matching runtime `experiment.json`, without refitting. Missing, altered,
incompatible or symlinked inputs fail before Q4 acquisition. See
[reviewed-bundle adoption](docs/cicd/7_CONFIGURABLE_DELIVERY.md#reviewed-frozen-bundle-input--7-december-2026).
This capability does not itself adopt local results or authorize publication.

The small-bundle estimate above is historical, not a guarantee for the 200k
temporal-large forest/booster exports. Measure the new artifacts and review
release storage/transfer constraints separately; smaller-size diagnostic weights
do not belong in the release bundle.

## Configuring models, features and seeds

Choose the local experiment, such as [compact.json](configs/training/compact.json)
or [temporal-large.json](configs/training/temporal-large.json);
[notebook.json](configs/training/notebook.json) remains the historical release
example. [schema.json](configs/training/schema.json) defines accepted values.
The exact experiment travels inside the reviewed manifest. CI and VM1 validate
it against the current schema/catalog and verify each recipe, hyperparameter
set, seed, effective feature contract and predictor checksum. The explicit
experiment argument on the lower-level verifier remains available for checking
against a separately selected preset.

| JSON setting | What to change |
| --- | --- |
| `models` | Compact/staged experiments select family names with empty `parameters`, using the sourced baseline catalog. Joint/nested experiments retain fixed parameters and optional grids. |
| `features.source_sets` | Each inner list is one complete set of **included** raw fields. For example, `[["DISTANCE"], ["DISTANCE", "CRS_ELAPSED_TIME"]]` compares distance alone with distance plus scheduled flight duration. Every family sees the same declared alternatives. |
| `features.derived_ablation` | `{"enabled": true}` enumerates all compatible nonempty derived-feature subsets, optionally from an explicit `candidates` catalog. Do not combine with `source_sets`, raw exclusions or ranked selection. |
| `validation.search_protocol` | `compact` runs the 48-recipe/three-policy two-window study and small grid. `staged` runs bounded screening/tuning/recheck/confirmation before five final seeds. `joint` evaluates its declared complete candidate grid; omitted/`nested` retains inner tuning. |
| `features.date_encodings`, `clock_encodings`, `numeric_scalers`, `representations` | In derived-ablation mode, date/clock encodings define candidate alternatives; cross compatible feature subsets with scalers/projections. Legacy mode crosses source sets with whole-recipe encodings. |
| `validation.seeds` | Compact/staged search retains five classifier seeds on fixed training/validation populations. Each is trained and validated; `selection.seed_policy` determines which artifacts reach VM1. |
| `validation.max_per_split`, `resources`, `selection.minimum` | Set sample caps for local development, fit/resource limits and optional minimum validation scores. The notebook displays the fit budget before training. |
| `selection.seed_policy` | `best_validation` selects one validated seed artifact per family and exports a selected-only VM bundle. Omitted/`all_seeds_mean` preserves legacy cross-seed Q4 comparison. |
| `compact_search` | Window bounds, actual training/holdout/final sample limits, three policies, shortlist and per-model small grids. The temporal-large preset adds encoding-diverse promotion and a prespecified multi-size learning curve; see its guide. |
| `temporal_study` | Opt-in compact extension with the fixed 50k/100k/200k sizes, seeds 42–46, 200k export size and 10k shared natural validation sample. |
| `staged_search` | Historical bounded screening, promotion, parameter batches, feature rechecks, confirmation seeds and sample limits; see the staged experiment. |
| `resources.execution` | Bounded local training workers, thread/CPU and memory reservations, `accelerator: "cpu"` or `"auto"`; requires checkpointing. |
| `resources.checkpoint` | Set `enabled: true` for durable local training tasks; continue the same run explicitly with `--resume`. |
| `resources.cache` | Enable bounded run-scoped reuse of extraction, fold-fitted encoding/scaling/PCA/LDA and transformed matrices. Set `max_bytes` (serialized payload budget) and `max_entries`. |

Validate edits from the repository root:

```bash
python -m check_jsonschema --schemafile configs/training/schema.json configs/training/compact.json
```

The notebook defaults to compact mode; select it explicitly with
`LAIA_NOTEBOOK_EXPERIMENT=configs/training/compact.json`. Historical experiments remain opt-in. The same
compact protocol is available through `scripts.training.run_experiments`; its
`--dry-run` rejects over-budget work before data loading. Joint training exports
frozen local finalists; VM Delivery owns Q4 evaluation and MLflow tracking.
The active Delivery workflow derives the matching experiment from the reviewed
manifest selected by `LAIA_FINALIST_MANIFEST`. An opt-in export still requires
reviewed bundle adoption before publication; changing a local preset alone does
not change the release.

## Training, ranking and one final model

| Stage | Period and population | Decision |
| --- | --- | --- |
| Local training | Two 2022 chronological windows; then a fixed larger all-2022 sample | Compact mode compares encoding/policy pairs at sourced baselines, tunes the best two pairs per family, then freezes one recipe and refits five classifier seeds. Historical joint/staged/nested behavior remains reproducible. |
| Local validation | One shared natural January–September 2023 sample | Evaluate all five frozen seed artifacts per family; keep full class/probability reports and select one seed artifact. No encoding or parameter changes based on these scores. |
| VM1 test | All eligible flights in October-December 2023, one common population | New compact/staged bundles test one validation-selected artifact per family. Legacy bundles compare family means across seeds. |

For compact/staged experiments, validation selects one seed artifact per family before Q4; legacy bundles use the first configured deployment seed. No model, transform or threshold is fitted on VM1. Q4 selects the winning family, so its reported scores are selection evidence.

Joint CV scores are configuration-selection scores. January–September 2023
evaluates the frozen selections separately; using those results to redesign the
experiment also makes that period selection data.

The exhaustive example enables a run-scoped cache with a 128 MiB serialized
payload budget and 256 entries. Derived-feature computations can be shared across
subsets; equivalent encoding/scaling fits can be shared across projection arms;
each exact subset/fold projection can be shared across models and parameter
settings. Keys bind ordered training rows, labels, seed, feature contract,
transformation settings and code/library identity. Held-out rows are transformed
without fitting; changed training inputs invalidate reuse. LRU eviction and
oversized-entry bypass bound stored payloads, not total process RSS. Exported
predictors remain self-contained and inference works with caching disabled.
This cache lasts for one run and reads no cache files from disk. Successful
exports include `cache.json` counters; classifier fit counts and experiment
coverage are unchanged. The exhaustive example also enables
`resources.checkpoint.enabled`. Start a new local joint run normally; repeat its
CLI command with `--resume` and the same output directory to continue it.
Verified completed folds, final refits and validation results are reused;
unfinished or corrupt tasks are recomputed. Identity checks bind exact inputs,
configuration, training source and runtime. An exclusive OS lock prevents two
writers. The in-memory preprocessing cache is rebuilt after interruption.

Notebook continuation uses `LAIA_NOTEBOOK_RESUME=1` plus the original explicit
`LAIA_NOTEBOOK_OUTPUT_DIR`. Preserve the entire run directory, including SQLite
companions. `run_state.json` reports status/counters; checkpoints are local
operational files, separate from the frozen release contract. Full workload caps
still apply. See [resume instructions and limitations](docs/model-development/DERIVED_FEATURE_ABLATIONS.md#resuming-interrupted-joint-training).
The exhaustive example now requests up to two spawned fold workers with one
thread each, capped by CPU and memory admission. Caches are private to each
worker; only the parent writes checkpoints. `accelerator: "auto"` probes
XGBoost/LightGBM GPU support, falls back to CPU and serializes GPU fits.
Forest, feature processing and PCA/LDA stay on CPU. The default Linux XGBoost
package is CPU-only; GPU training needs a separate compatible environment.
See [execution budgets, GPU setup and limitations](docs/model-development/DERIVED_FEATURE_ABLATIONS.md#bounded-parallel-execution-and-optional-gpus).
Memory reservations are admission controls, not hard RSS/VRAM limits. Auto mode
also admits possible CPU retries; the full example remains blocked by its caps.

A [local BTS benchmark](docs/model-development/benchmarks/2026-12-06/REPORT.md)
on this i9-9900K machine recommends **8 workers × 1 thread** for bounded dedicated
runs, or **4×1** for lighter use. The repeated 30-fold workload took about15s
at8×1 versus66.5s at1×1, peaking at about2.1GiB summed process-tree RSS.
The portable checked-in default remains2×1. The historical exhaustive search is **not currently
feasible**: conditional throughput extrapolations are8–14years, and eager
candidate/report storage exceeds local RAM/disk. Streaming and compact diagnostic
storage are required before considering a full run; no combinations were removed.

The [new staged timing pilot](docs/model-development/benchmarks/2026-12-06-staged/REPORT.md)
completed 447 attempts including 15 final refits in about four minutes, peaking at
1.87GiB summed RSS. Stage-weighting projects about31minutes for the configured
4,350-attempt budget. Allow45–90minutes end to end once archives are available;
this was a preliminary planning allowance; the subsequent complete staged run is recorded above. It applies to
the declared 2,000/10,000-row limits, not all raw BTS flights.

Compact and historical staged experiments use `selection.seed_policy: "best_validation"`:
keep all five trained artifacts and validation scores locally, then export only
one validation-selected predictor per family under `vm-candidates/<bundle-id>/`.
The VM tests those three exact candidates; MLflow records their own selected
seeds/hashes, all-seed validation evidence and the exact Q4 winner. Transfer the
selected-only directory returned by the CLI, preserving the full local run for
inspection. See [selection, verification and handoff](docs/model-development/VALIDATION_SEED_HANDOFF.md).
The compact cap is 975 CPU fits (historical staged cap 4,350); both retain 15 local validation evaluations. VM inference
now evaluates three artifacts. Existing default release bundles keep their policy.

## Pipeline, configurations, variables and data splits

1. **PR targeting develop:** hosted CI runs fixture tests and verifies the reviewed manifest selected by `LAIA_FINALIST_MANIFEST` (default `configs/finalists/manifest.json`), its embedded experiment and artifact/audit hashes. The contract job reads JSON and hashes bytes; it does not deserialize predictors or fetch BTS data.
2. **Reviewed merge to develop:** successful push CI triggers Delivery on the self-hosted VM1 runner. Before acquiring the three Q4 archives it verifies that same bundle in the pinned environment and stages exact candidates, matching experiment and audits read-only. Q4 evaluates one selected seed per family for new-policy bundles, all seeds for legacy. Missing or inconsistent configuration/artifacts stop the release.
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

The registered version refers to the exact validation-selected artifact of the Q4-winning family for the staged policy (the first configured seed for legacy bundles). Its model artifacts include the predictor, feature JSON and release report. The winner's `test.macro_f1` records that single deployable predictor's score for comparisons with production. Staging and production use the registered version and the matching image digest.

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

### Notebook feature study update — 2026-12-06

The notebook now defaults to `configs/training/compact.json`; the earlier staged default is historical. Its descriptive study retains distributions/violin plots, Kruskal–Wallis H tests, Cramér’s V, Spearman correlation, encoding diagnostics and temporal/subgroup analysis for raw and derived features. The obsolete top-k scoring/policy export and manual raw-feature shortlist interface have been removed. These statistics do not filter the staged search. Legacy selection-policy code/configuration remains for compatibility with earlier experiments. Full staged execution retains five final seeds for XGBoost, LightGBM and random forest and exports one validation-selected artifact per family.

Full configured run completed on 6 December 2026: **4,200 classifier fits**, **31min10s**, peak**2.81GiBRSS**, all 21 development archives, five final seeds per model, three verified validation-selected VM candidates. Selected seeds: forest 44, XGBoost 42, LightGBM 42. Selected validation macro-F1:0.341692/0.336346/0.337046 respectively; severe-delay recall remains low(3.6–4.1%). Full features, parameters, per-seed scores, hashes and limitations: [experiment report](docs/model-development/experiments/2026-12-06-staged/REPORT.md). No VM transfer/publication performed.
