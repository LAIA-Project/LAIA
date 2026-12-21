# LAIA group 6 · Presentation and defense guide

Prepared 20 December 2026 for @jnmonsanto from local main at 9119f8c, the [report](../report/intermediate-report.tex), [project memory](../memory/PROJECT_STATE.md) and repository files. No VM connections, live GitHub checks, model loading or execution. Treat installed services as a documented inventory, not a package audit.

**Opening.** We predict arrival-delay severity before scheduled departure. The key engineering challenge is preserving what the model knew at prediction time, reproducing the exact model we evaluated and measuring it when labels arrive later.

**Three different outcomes.** The last successful production record is a decision tree, seed 42, MLflow v11, release r47876601339-1. A later ExtraTrees model, seed 45, v13, won a four-family comparison and reached staging. The probabilistic-history cascade stayed experimental. The last workflow-state check on 11 December recorded Delivery and Deployment manually disabled and CI and Staging active. Local main now includes the changes through PR #60, including the hosted admission checks described as pending in older notes. A merge alone proves neither enablement nor rollout.

## 1 · Draw the system

```text
Developer ── SSH/DVC ── VM1 versioned files
    └── Git push/PR ── GitHub Actions ── jobs picked up by VM1 and VM2 runners
VM1 Delivery ── winner + metadata ── MLflow on VM1
    └── image ── GHCR ── same digest ── VM1 staging and VM2 production
Client ── HTTP /classify ── VM2 Nginx ── API ── local SQLite ── shipper ── HTTPS ── VM3
Evaluator ── delayed /labels ── VM2 API and SQLite ── shipper ── VM3 ledger ── reports and metrics
VM3 ── HTTPS probes and metrics requests ── VM2
VM2 deployment ── production alias update ── VM1 MLflow
```

All three use the recorded Ubuntu Server 22.04 template. The [VM inventory](../vm/1_VM-configs.md) reflects the addresses reported on 21 December 2026. Only VM1 changed since November. Each role depends on a single host. [Route evidence](../monitoring/3_VM_DEPLOYMENT.md)

### VM1 · laia-dev · 10.17.0.200 · 6 vCPU, 8 GiB, 50 GB

The [DVC remote](../../.dvc/config) still points to the November address, `10.17.0.155`. The live DVC and MLflow endpoints remain unverified.

- Two separate self-hosted GitHub Actions runner services accept jobs labelled flight-training and flight-staging. They share physical resources. Hosted authorization precedes internal PR jobs. Moving compute here conserved GitHub-hosted minutes, while broad model search moved off this machine to avoid contention.
- Docker Engine runs isolated jobs and services. Its CLI controls containers, containerd manages their lifecycle, Buildx builds images and Compose groups multi-container stacks. Python runs project helpers and tests. CI provisions Node for workflow-policy testing. CI utilities need not all be permanent host installations.
- DVC keeps small version pointers in Git and actual bytes in an SSH-accessible store under /srv/laia/dvc-store. Development and Q4 have separate pointers. Original ZIP experiments have their own archive hashes. Later DVC storage cannot recreate their original execution lineage.
- MLflow Tracking stores runs, parameters, metrics and artifact references. The Model Registry gives the winner a version and staging/production aliases. PostgreSQL holds structured metadata. Persistent artifact storage holds larger files. The [VM plan](../vm/0_THREE_VM_CONFIGURATION_SHEET.md) specifies Compose, persistent volumes and a private authenticated proxy. Exact current service units and versions are unverified.
- Staging first runs a disposable API container. A passing candidate replaces a persistent service behind Nginx on host loopback port 8001. Nginx routes requests to the backend. A failed replacement smoke test can restore the previous image.

### VM2 · laia-prod · 10.17.0.162 · 2 vCPU, 4 GiB, 25 GB

- The flight-production runner executes deployment helpers. Docker pulls the staged image from GitHub Container Registry (GHCR). A digest identifies immutable image content. A Git tree identifies the complete source snapshot. A predictor checksum identifies model bytes. Each answers a different reproducibility question.
- Nginx accepts business traffic on port 80 and proxies to the API on 8000. Separate HTTPS routes support health probes and protected metrics. The image contains pinned runtime dependencies, serving code, fitted predictor and matching feature configuration. The app loads the trusted joblib artifact at startup. No per-request MLflow or DVC lookup is needed.
- SQLite provides a durable local queue outside the replaceable API container. A separate shipper retries authenticated HTTPS uploads to VM3. Stable event IDs make retries idempotent. VM3 downtime can create a backlog. Exhausted or failed VM2 storage threatens durable recording. VM3 never opens VM2's database remotely.

### VM3 · laia-monitor · 10.17.0.152 · 2 vCPU, 4 GiB, 25 GB

The [Compose files](../../deploy/monitoring/) describe continuously running services. VM3 has no recorded Actions runner. Operators commission this stack separately. The production workflow configures the producer on VM2.

| Component | Purpose |
|---|---|
| Nginx | HTTPS ingestion and protected reports to backend 8002, authenticated Grafana on 8443 to backend 3000 |
| Central monitoring service and SQLite ledger | Deduplicate predictions, join delayed labels, retain model identity, compute reports and expose metrics |
| Prometheus | Scrape time series and evaluate alert rules |
| Blackbox exporter | Probe endpoints independently, including whether the production API responds |
| Grafana | Query metrics for service health, coverage, class shares, performance and drift |
| Alertmanager and private receiver | Group and route alerts to a private endpoint. External email/chat delivery is unconfirmed |

Node exporters were not recorded as installed, so host-level rules lack their inputs. The 11 December VM3 record shows six healthy containers, followed by a flight-date aggregation failure under a 64 MB temporary filesystem. Streaming counts replaced a disk-heavy sort in 54f802e, merged via #58. The local fix does not establish a subsequent VM3 redeployment. This is a useful example of why a green health endpoint cannot validate every dashboard.

## 2 · Follow a flight through the data pipeline

Predict on eligible BTS domestic flights. Exclude cancellations, diversions, invalid targets and unusable required inputs. An arrival 14 minutes late is on_time, 15–59 is moderate_delay, and 60 or more is severe_delay. Early arrivals are on_time. Actual arrival delay supplies supervision only. Eligibility based on eventual outcomes limits the population to which reported scores apply.

| Raw input | Representation and reason |
|---|---|
| FL_DATE | Month, day of month, weekday and chronological split key. Year is constant during 2022 fitting. |
| OP_UNIQUE_CARRIER, ORIGIN, DEST | Nominal categories. Airport codes have no numerical order. |
| CRS_DEP_TIME, CRS_ARR_TIME | Scheduled local clocks. Parse 0830 as 08:30. Scheduled arrival is known in advance. |
| CRS_ELAPSED_TIME, DISTANCE | Published duration in minutes and distance in miles. Subtracting local clocks across time zones would be wrong. |

Exclude actual departure, taxi and airborne times, actual arrival and delay causes. Unverified aircraft assignments and future weather observations would also violate the information cutoff. For a cyclic feature encode sine and cosine of its angle so midnight stays close to 23:59. Fit vocabulary, median/interquartile scaling and any projections only on training rows. Package these transformations with the estimator. CatBoost uses native categorical values in this study. Other finalists use sparse one-hot categories. Serving must handle unseen values.

## 3 · Reproduce and explain local training

[Lifecycle and commands](PROJECT_LIFECYCLE.md) · [Experiment runner](../../scripts/training/run_experiments.py) · [Temporal configuration](../../configs/training/temporal-large.json)

Use Python 3.10 in a virtual environment with requirements-flight-dev.txt and requirements-experiments.txt. Add requirements-dvc.txt for DVC. The following illustrates the documented local route with the 21 development archives already restored. No command was run for this guide.

```bash
python -m scripts.training.run_experiments --experiment configs/training/temporal-large.json --dry-run
python -m scripts.training.run_experiments --experiment configs/training/temporal-large.json --output artifacts/my-temporal-study
```

The first invocation validates and counts work. The second requires a fresh output directory and local development data. An explicit --data list can supply verified ZIPs instead. Keep October–December 2023 out of this list. The notebook and CLI share [local finalist logic](../../scripts/training/local_finalists.py). The feature contract is in configs/flight_features.json. Experiment JSON defines families, representations, search windows, budgets, policies, grids, seeds and export size. [Configuration expansion](../../laia_flights/training/configuration.py) constructs recipes. The temporal study uses the compact search engine with four windows. Its disabled generic feature-selection flag is compatible with active encoding search.

### Why search changed

1. EDA inspected missingness, support, imbalance and redundancy. Kruskal–Wallis, Cramér’s V and Spearman helped describe associations. Fold-local top-k ranking protected holdouts but tested only ranking prefixes and could miss interactions.
2. Exhaustive derived-feature exploration implied up to 887,806,515 fits, an estimated 8–14 years. A staged approach completed 4,185 search fits and 15 refits, yet severe recall remained near 4%. Initial screening had only 69 severe cases. All winners used two LDA axes. That association cannot isolate LDA as the cause.
3. Compact search kept all eight sources and varied representations and class balance. It used two 2022 windows and random forest, XGBoost and LightGBM. The temporal-large study expanded seasonal coverage and changed the families. A later temporal-categorical experiment fixed calendar and clock encodings and tried 128 settings per family. Changing both grid and encoding complicates causal comparisons.

### How the four-family study works

1. **Split by time.** Expand training from 1 January 2022 through 15 April, July, October or December. Validate on the remainder of each respective month. Each fold fits up to 10,000 rows and scores up to 5,000 naturally distributed rows. Random shuffling across years would allow future patterns into earlier fits.
2. **Screen.** [Compact search](../../laia_flights/training/compact.py) combines three calendar choices with four choices for each clock, giving 48 recipes. Calendar can be numeric, categorical or cyclic. Clocks add whole-day cyclic minutes to those three hour/minute alternatives. Compare natural training, class-weighted loss and balanced samples of distinct flights. Balanced RF accepts only natural external samples because individual trees balance internally.
3. **Tune.** Use seed 42 and rank by mean holdout macro-F1. Retain three distinct encodings per family with their policies. Test family-specific grids such as LightGBM leaf count, minimum child support and regularization. Original baselines stay eligible. Select one recipe per family. This bounds compute but can miss a recipe that performs well only after tuning.
4. **Refit.** Take nested 50k, 100k and 200k samples from all of 2022 within each policy. Fit from scratch at seeds 42–46 on fixed rows. Four families × three sizes × five seeds gives 60 evaluations. The export size was fixed at 200k in advance. The study recorded 2,352 classifier fits including final fits, in 1h22m21s. Configuration permits eight single-thread workers and 12 GiB total memory budget. The study used one GPU slot for LightGBM OpenCL and CatBoost CUDA, with forests on CPU. Checkpoints, caches and journals reduce repeated work. Changed inputs or configuration need a fresh study.
5. **Validate locally.** Use the same natural January–September 2023 sample of 10,000 flights, with 7,793 on time, 1,452 moderate and 755 severe. Select one 200k seed per family. Five-seed variation describes estimator randomness on fixed data. It does not measure uncertainty across future seasons.
6. **Freeze.** Review [configs/finalists](../../configs/finalists/) with experiment, selection, validation, manifest and content-addressed blobs. The manifest binds archive hashes, recipes and artifacts. The [contract checker](../../scripts/training/finalist_contract.py) checks declarations and checksums before trusted inference. A local experiment alone cannot update production.

| Family | Mechanism | Selected calendar / departure / arrival | Policy |
|---|---|---|---|
| LightGBM | Sequential boosted trees correct earlier errors | numeric / numeric / cyclic | class weights |
| CatBoost | Boosting with native categorical handling | categorical / numeric / numeric | balanced unique sample |
| ExtraTrees | Average many randomized trees and split thresholds | cyclic / numeric / cyclic | class weights |
| Balanced RF | Random forest with class balancing per tree | numeric / cyclic minutes / cyclic | internal balancing |

## 4 · Read the scores without mixing experiments

| Artifact | Local five-seed mean macro-F1 | Selected seed local macro-F1 | Q4 macro-F1 | Q4 accuracy | Q4 severe precision / recall |
|---|---:|---:|---:|---:|---:|
| LightGBM 42 | .386315 | .386320 | .348256 | 56.00% | 7.16% / 30.07% |
| CatBoost 44 | .379646 | .381771 | .340721 | 54.32% | 6.41% / 33.26% |
| ExtraTrees 45 | .384796 | .386895 | .351930 | 57.49% | 6.74% / 33.65% |
| Balanced RF 46 | .377258 | .380122 | .328222 | 50.31% | 6.23% / 43.65% |
| Earlier production tree 42 | separate study | separate study | .332676 | 82.58% | 6.41% / 0.59% |

[Reported results](../report/intermediate-report.tex) · [Frozen ranking implementation](../../scripts/training/frozen_delivery.py)

**Why macro-F1?** Precision asks how many severe predictions are correct. Recall asks how many actual severe delays are caught. F1 is their harmonic mean per class. Macro-F1 averages the three F1s equally. An always-on-time rule gets 77.93% local validation accuracy but zero severe recall and about .292 macro-F1. This local baseline uses a different population from Q4.

**Which model won?** LightGBM led the local mean. ExtraTrees led the selected artifacts locally and on the 1,725,357 eligible Q4 flights. Balanced RF caught the greatest fraction of severe cases. The earlier production tree missed over 99% of severe cases despite high accuracy. ExtraTrees caught about one in three, but only about seven in 100 severe alerts were correct. A real decision would need the cost of missed disruptions versus false alarms.

**Is Q4 independent?** It is chronologically separate from fitting. Delivery selects a family on it, and previous studies used it. January–September validation also informed redesign and seed selection. Neither score is an untouched estimate of the entire selection procedure. A fresh future period would provide stronger evidence.

**Where does the cascade fit?** Separate research enriched schedules with historical priors, traffic, recent delays, volatility and calendar context. Only prior observations received before prediction can contribute. A LightGBM stage predicts any delay and a CatBoost stage estimates severity conditional on delay. Multiplying the probabilities gives severe risk. Calibration and decision policy add separate fitting choices. The matched flat model scored .406953 versus .404415 cascade mean macro-F1. The cascade had slightly higher severe recall, 8.77% versus 7.95%. Later operational tuning reused validation labels. Stateful bootstrap, callback parity, latency, monitoring and Q4 commissioning remained unresolved. These local scores cannot be compared directly with production Q4. [Research context](../../README.md#unreleased-probabilistic-feature-research-and-release-decision)

## 5 · Explain every GitHub event

These are the workflow definitions in this checkout, conditional on GitHub enablement, permissions, runners and successful upstream jobs. Team policy requires a task branch, another member's approval and passing checks before develop. Main promotion is separately reviewed. The YAML alone cannot establish branch protection.

| Event | Consequence |
|---|---|
| Local commit | No GitHub event. |
| Push a task branch without an open PR | No general feature-branch push workflow. |
| Open or reopen a PR to any target | Hosted moderation checks collaborator status. For develop, CI also starts independently. |
| Push more commits to an open develop PR | PR synchronize reruns CI. New CI can cancel stale CI for that PR. |
| Close without merging | No release. |
| Merge to develop | The develop push reruns CI on integrated code. Only a qualifying successful push CI can start Delivery, followed by Staging. |
| Manually dispatch CI | Runs authorization and tests. Cannot start Delivery. |
| Open PR to main | Open/reopen moderation applies. No main-target PR CI in these files. |
| Merge to main | Main push triggers Deployment when enabled. No retraining or fresh image build. |

There is no documentation path exemption. A documentation-only merge can affect release eligibility. Release concurrency groups serialize their own stages, while separate VM1 jobs can still compete for resources.

### A · [Close External PRs](../../.github/workflows/close_external_prs.yml)

On GitHub-hosted Ubuntu, pull_request_target runs trusted base-branch logic and checks collaborator status without checking out proposed code. It can close an external PR. CI needs its own admission step because moderation and CI can start concurrently.

### B · [CI](../../.github/workflows/1_ci.yml)

1. Hosted **authorize** checks the PR author before allowing internal jobs. Unknown authors and failed permission lookups block admission. Trusted collaborators still execute code on a persistent runner.
2. VM1 **test** checks out the precise proposed head or push revision, provisions Python and Node, installs dependencies and checks package consistency. Actionlint checks workflow syntax and embedded shell, Ruff checks Python quality, mypy checks types, schema checks reject malformed feature definitions, and pytest runs automated tests.
3. Build a runtime-only image without publishing it. Exercise deployment and rollback in isolated containers, model compatibility and batch API behavior. Validate alert rules, start an isolated monitoring stack, exercise the prediction-to-label loop, remove temporary resources and upload a sanitized report. Synthetic acceptance checks establish software behavior, not predictive accuracy.
4. VM1 **finalist-contract** runs only for authorized develop PRs. It validates declared recipes, audits and hashes without deserializing predictors. Delivery checks again before Q4.

### C · [Delivery](../../.github/workflows/2_delivery.yml)

A workflow_run must identify successful CI from a same-repository push to develop. VM1 checks out the tested revision, verifies MLflow access and disk space, isolates the workspace, builds a pinned inference environment, verifies the frozen bundle and restores only the three Q4 archives through DVC. It runs inference with no refitting, seed changes or threshold tuning. Rank by macro-F1, then delay precision, severe recall and model name. Log finalists and register the exact winner in MLflow. Docker login and Buildx publish the serving image to GHCR. Actions uploads a candidate manifest and report and removes temporary resources.

### D · [Staging](../../.github/workflows/3_staging.yml)

After successful same-repository Delivery, VM1's staging runner downloads the candidate manifest for that run, checks provenance and verifies the candidate source tree. It pulls the digest, starts a temporary container and checks model identity and API behavior. After smoke checks, replace persistent staging and verify again. Record the result, update the staging alias for the accepted model and upload validated release evidence. No automatic merge to main follows.

### E · [Deployment](../../.github/workflows/4_deployment.yml)

On a main push in LAIA-Project/LAIA, VM2 searches for staged evidence with identical Git tree content. Merge commits can have different commit hashes and identical trees. A changed README can also make two trees differ. Missing matching evidence blocks rollout. Verify the candidate-to-staging chain and image identity, prepare the persistent producer and shipper, and warn on a worse score. The comparison is advisory. Roll out the precise staged digest, check readiness and verify forwarding. A readiness failure can attempt rollback. A later forwarding failure can fail the job with the new service still running. The production alias update is best effort after successful rollout and monitoring. Upload deployment evidence and clean up. An alias alone cannot prove which process is serving.

## 6 · Monitoring from /classify to Grafana

**The API records what happened, the shipper delivers it, the central monitor calculates scores, Prometheus collects measurements and Grafana displays them.** Follow one illustrative live batch of three flights. These examples explain the implementation and are not captured production traffic.

```text
Evaluator                 VM2                                    VM3
POST /classify ─────► Flask ──► SQLite request + predictions
◄── classifications ───┘                │
                                       ├── shipper ── HTTPS POST /ingest ──► ledger
POST /labels ───────► Flask ──► SQLite labels + delivery queue                 │
◄── counts ────────────┘                └── shipper ── HTTPS POST /ingest ──► ledger
                                                                              │
                                                                    report snapshots
VM2 GET /metrics ◄────── scrape ────── Prometheus on VM3 ─── scrape ──► VM3 GET /metrics
                                             ▲       └── alert rules ──► Alertmanager
                                             └── PromQL queries from Grafana
```

### 6.1 · Receive the batch on VM2

Nginx proxies POST /classify to Flask on port 8000. The [serving API](../../laia_flights/serving/api.py) starts a timer and assigns a unique internal ID to each HTTP attempt. Keep two identifiers separate.

| Identifier | Example | Why it matters |
|---|---|---|
| Evaluator's request_id in the JSON body | batch-17 | Links the future callback to the original batch within the same mode |
| Server-generated ID in X-Request-ID | A unique UUID for this attempt | Distinguishes repeated HTTP requests, even if they contain identical flights |

The body contains an instances array, with a maximum of 2,000 rows and an 8 MiB request limit. The loaded /openapi.json describes the required fields. The mode separates live evaluation, sandbox tests and manual calls. Missing or unusable mode defaults to manual. A missing or unusable external ID can still allow prediction but prevents normal evaluator matching.

Flask normalizes each row and runs valid rows through the fitted predictor. It restores the original order, including repeated flights. An invalid row keeps the on_time fallback and a flag identifying it. A malformed envelope can fail the entire request. In this example all three inputs are valid and the response is:

```json
{"classifications":["on_time","moderate_delay","severe_delay"]}
```

### 6.2 · Make the prediction durable before responding

With monitoring enabled, Flask's after_request hook calls [record_request](../../laia_flights/monitoring/store.py). The local SQLite database acts as a persistent outgoing queue, also called a spool. It records the attempt time, status, elapsed processing time, model version, configuration hash, mode and identifiers. Successful requests also carry row positions, normalized inputs, available flight identities, predictions and fallback flags. Failed requests contribute service evidence without inventing predictions.

The latency measurement ends before the SQLite write and excludes later network delivery. If recording fails, Flask returns HTTP 503 with monitoring_unavailable instead of acknowledging a prediction it could not record. A VM3 outage alone need not stop classification while VM2 has writable space. At this point we know that the API answered and which classes it predicted. We cannot yet measure correctness.

### 6.3 · Deliver the prediction events to VM3

The [shipper container](../../deploy/monitoring/compose.shipper.yaml) runs independently of the Flask request. It shares the persistent VM2 store. The [shipping loop](../../scripts/monitoring/monitoring.py) and [transport code](../../laia_flights/monitoring/transport.py) implement the following sequence.

1. Read the last acknowledged request sequence from the central checkpoint. Read a bounded batch of up to 100 request events. One event can contain many flights.
2. POST the batch over HTTPS to VM3 /ingest. The shipper validates the server certificate using the configured CA and authenticates with an ingestion Bearer token. VM3 Nginx forwards the request to the [central Flask service](../../laia_flights/monitoring/service.py) on port 8002.
3. VM3 validates the payload and imports it into its own SQLite ledger. The response counts inserted events and recognized duplicates. VM2 advances the checkpoint only when the acknowledgement accounts for every event.
4. Send eligible labels using a separate central:labels checkpoint. The shipper limits these to requests already acknowledged by VM3. A callback can therefore arrive on VM2 before the first shipment without overtaking its prediction.
5. The configured loop waits five seconds when caught up and drains a healthy backlog immediately. Transport failures preserve unacknowledged work and trigger exponential backoff capped at 60 seconds. Cleanup protects unsent records.

**What if the acknowledgement is lost?** VM3 may have committed the batch already. VM2 resends it from the previous checkpoint. Stable event identities allow VM3 to recognize duplicates. This is at-least-once delivery with deduplication. A fresh client call to /classify is a separate attempt.

### 6.4 · Receive delayed truth back on VM2

Once outcomes are available, the evaluator calls **POST /labels on VM2** with live or sandbox mode, the original request_id, a labels array and a parallel outcomes array of objects. The API timestamps receipt. It matches by mode, external ID and original row position, preserving repeated flights. The batch length must match. A separate protected historical BTS importer uses full flight identity.

| Position in batch-17 | Prediction | Label received later | Effect |
|---|---|---|---|
| 0 | on_time | on_time | Correct |
| 1 | moderate_delay | severe_delay | Missed severe delay |
| 2 | severe_delay | severe_delay | Correct severe alert |

[record_outcomes](../../laia_flights/monitoring/store.py) stores each new label and queues its delivery in the same SQLite transaction. Invalid positions are skipped without shifting later labels. Identical repeated labels count as duplicates. Contradictions or size mismatches count as conflicts. Unmatched positions are reported. HTTP 200 alone does not establish that every row was inserted. Check the returned counts. A malformed callback can return 400 and a storage failure can return 503.

The shipper forwards these labels to the same VM3 /ingest endpoint. It checks counts for inserted, duplicate, expired and conflicting labels before advancing the label checkpoint. An acknowledged expired label cannot restore a prediction already removed by retention.

### 6.5 · Turn a ledger into performance measurements

The [report logic](../../laia_flights/monitoring/report.py) uses a time cutoff. A label received later cannot change what was knowable at an earlier cutoff. Before any labels, this example has three predictions, zero labelled rows and 0% coverage. After the three labels reach VM3 and the report refreshes, the example alone gives:

- **Coverage** = 3/3 = 100%. **Accuracy** = 2/3 = 66.7%.
- **Severe recall** = 1/2 = 50%. Of two actual severe delays, the model caught one.
- **Severe precision** = 1/1 = 100%. Its one severe alert was correct.
- **Macro-F1** = (1 + 0 + 2/3) / 3 ≈ 0.556. The moderate prediction was wrong and the moderate class contributes zero under the fixed three-class calculation.

These are teaching calculations for three rows. Actual panels aggregate the selected model and window. Small samples can suppress alerts. No actual severe examples means undefined severe recall. Missing labels can bias results, so read coverage and delay alongside scores. Mature coverage restricts the denominator to predictions old enough to expect a label when a maturity threshold is configured.

| Mode | Service window | Model window | Recorded retention |
|---|---:|---:|---:|
| Live and manual, reported separately | 6 hours | 3 days | 30 days |
| Sandbox | 1 hour | 1 hour | 24 hours |

Service reports include success and error counts and p95 latency. Model reports include confusion matrices, macro-F1, severe recall, fallback ratio and breakdowns by carrier and origin. Predicted and actual class shares use the same labelled rows. The flight-date table groups retained observations by scheduled flight date, which can differ from callback date. Drift compares adjacent windows using total variation for categories and maximum empirical-CDF distance for numeric features. A shift in inputs alone cannot prove accuracy fell.

### 6.6 · Prometheus pulls two different /metrics endpoints

[Prometheus on VM3](../../deploy/monitoring/prometheus/prometheus.vm.yml) scrapes every 15 seconds using a read token separate from ingestion credentials. Both Flask handlers return Prometheus text format 0.0.4. The Python service formats named samples and labels directly. Prometheus stores time series, while individual flight records remain in SQLite.

| Job and path | How it is generated | Examples |
|---|---|---|
| flight-producer · VM2 HTTPS /metrics through Nginx to 8000 | Registered when monitoring and read token are configured. Reads queue state and process-lifetime callback counters at scrape time. | laia_monitor_pending_events, laia_monitor_oldest_pending_timestamp_seconds, laia_monitor_label_rows_total |
| monitoring · http://monitoring:8002/metrics on VM3's Compose network | A background thread recalculates all modes every 60 seconds by default. The endpoint returns the cached report without rescanning SQLite per scrape. | laia_monitor_request_p95_seconds, laia_monitor_label_coverage, laia_monitor_macro_f1, laia_monitor_severe_recall, laia_monitor_drift_score |

A **pending event** is waiting for transport. A **pending label** is missing ground truth for a prediction in the report. An empty shipping queue can coexist with thousands of unlabelled flights. Windowed metrics are gauges and can fall as records age out. Callback counters can reset when the API process restarts. Undefined scores are omitted.

The [VM3 Compose overlay](../../deploy/monitoring/compose.vm.yaml) mounts a [production target file](../../deploy/monitoring/targets/production-producers.json) that still lists the old VM2 address 10.17.0.230. The [recovery record](../monitoring/3_VM_DEPLOYMENT.md) reports 10.17.0.162. This guide describes configured behavior without confirming live target health.

### 6.7 · Show the result in Grafana

Open **LAIA flight service and model monitoring**, select the correct mode, model and time range. The [provisioned data source](../../deploy/monitoring/grafana/provisioning/datasources/prometheus.yml) points Grafana to http://prometheus:9090. The [dashboard](../../deploy/monitoring/grafana/dashboards/flight-monitoring.json) refreshes every 30 seconds. Its overall macro-F1 panel uses this PromQL selector:

```promql
laia_monitor_macro_f1{mode="$mode",scope="overall",model_version=~"$model"}
```

Grafana substitutes the dashboard variables and plots the returned series. Python has already calculated the score. The panel selects the overall scope so airline and airport series do not get mixed into the aggregate.

**Suggested demonstration order**

1. **Overview and Service health.** Check endpoint availability, request outcomes and p95 latency. Blackbox probes availability independently of the application counters.
2. **Event delivery.** Check pending events, oldest pending event, last event received, report age and scrape targets. A growing queue points to delivery trouble. A stale report despite successful scrapes can indicate a failed refresh.
3. **Model performance.** Compare predictions with labelled rows and check coverage before interpreting macro-F1, severe recall, class shares or the flight-date table. Inspect fallback, airline, origin and drift panels to investigate changes.
4. **Alerts.** Prometheus evaluates [rules](../../deploy/monitoring/prometheus/alerts.yml) every 15 seconds. Alertmanager groups and routes firing alerts to the private receiver. One configured example is fallback above 20% for 15 minutes. Grafana displays the alert state. No automatic retraining, rollback or promotion follows.

**Why a callback does not change the graph immediately.** The label must be shipped, included in a report refresh, scraped and queried by Grafana. The nominal cadences are 5, 60, 15 and 30 seconds respectively. They run independently. These intervals are not an end-to-end guarantee. If a score is missing, check the selected mode and model, label coverage, transport backlog, report age and scrape health before blaming the model.

## 7 · Suggested ten-minute presentation

| Time | Show | Main point |
|---|---|---|
| 0–1 min | Problem and one flight | Prediction cutoff and imbalance define the problem. |
| 1–3 min | Three-host diagram | Distinguish data, model tracking, image distribution and monitoring traffic. |
| 3–5 min | Timeline and one encoding example | Explain bounded search, time ordering and the three selection decisions. |
| 5–7 min | Results table | Explain precision/recall, the change in winner and why staging differs from production. |
| 7–9 min | GitHub event table | Follow a reviewed change from PR to immutable release. |
| 9–10 min | Delayed-label loop and limitations | Explain missing-label bias, false alarms and what needs new evidence. |

**Closing answer.** The system can trace a flight prediction to a packaged model and later evaluate it against a callback. The principal scientific limitation is severe-delay precision. The principal release limitation is that promising local or staged results still need a separately verified production rollout.
