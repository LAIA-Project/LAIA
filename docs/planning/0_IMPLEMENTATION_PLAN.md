# Flight delay severity prediction: engineering and delivery plan

> **Current architecture reconciliation, 8 December 2026 — @jnmonsanto:**
> [implemented CI/CD architecture](../cicd/2_CICD_SUMMARY.md) and
> [README](../../README.md#infrastructure-and-deployment) supersede this plan's
> proposed execution placement, workflow triggers and technology shortlist.
> Search/training/validation run locally; optional DVC development inputs feed
> reviewed frozen exports. VM1 self-hosted CI gates Q4 inference/MLflow/GHCR and
> persistent staging; a separately reviewed main push deploys the same staged
> tree/digest to VM2 with durable spooling and independent VM3 monitoring.
> Serving is Flask, prediction storage SQLite, runtime Python 3.10; FastAPI,
> Parquet/Pandera/Evidently and automatic CT below are proposals, not evidence
> that those technologies or gates are implemented. Original dated planning
> text is retained for rationale, not current operating commands.

> **25 October 2026 feature implementation revision — jnmonsanto:** the first local flight adaptation uses full-column raw monthly archives, shared configured feature/API validation, and fixed disjoint 2022 train / January–September 2023 validation / October–December 2023 test periods. These replace the earlier compact acquisition/expanding-fold defaults for this iteration. See [feature contract](../feature-engineering/2_FEATURE_CONTRACT.md); other architecture recommendations below remain proposals unless independently verified.

> Infrastructure authority, updated 16 October 2026: use [1_VM-configs.md](../vm/1_VM-configs.md) for actual VM resources/IPs and [0_THREE_VM_CONFIGURATION_SHEET.md](../vm/0_THREE_VM_CONFIGURATION_SHEET.md) for consolidated provisioning, security and per-VM setup. Older sizing hypotheses and generic hostnames below are planning history, not the selected allocation.

Planning date: 12 October 2026. Assignment reviewed: v1.1, updated 12 October 2026.

Architecture revision: 13 October 2026. Three VMs are now the recommended layout; two VMs remain the fallback if DEI cannot supply a third machine. Both setup paths below are planning instructions, not infrastructure already provisioned.

This document is a proposed implementation plan, not an implementation. Dates, resource estimates, model choices, and operational thresholds below are recommendations unless explicitly identified as assignment requirements. Decisions should be revised when actual data, VM specifications, and evaluator documentation become available.

## 1. What is available and what the assignment requires

The entire recursive Project folder initially contained two files: `mlops_project_flight.v1.1.pdf` and `groups_v2.pdf`. Both were read in full. There were no subdirectories, flight datasets, project source files, or project baseline repository in that folder. The group document is administrative; the assignment supplies the technical requirements. Its changelog records initial release on 11 October and the current revision on 12 October.

Adjacent practical material was inspected for context. It contains Docker exercises, an Iris training/Flask/GitHub Actions example, and a predictive-maintenance notebook/service. Those are teaching scaffolds, not the flight project implementation. Installed dependencies, Git internals, and serialized model binaries are not project source and were not exhaustively read or executed.

### Required behavior

| Area | Assignment requirement | Planned evidence |
| --- | --- | --- |
| Data | Develop using BTS domestic flight records from 2022 and 2023 | Source manifests, checksums, data quality and split reports |
| Population | Exclude cancelled/diverted flights and records without valid arrival delay | Explicit eligibility rules and exclusion counts |
| Features | Only information available before scheduled departure | Field availability audit and enforced allowlist |
| Target | Below 15 minutes: `on_time`; 15 to below 60: `moderate_delay`; 60 or above: `severe_delay` | Boundary tests, fixed class mapping |
| API | POST `/classify`, request containing `instances`, response containing `classifications` | Contract tests and registered endpoint |
| Batch behavior | One class per input, original order preserved | Batch equivalence and ordering tests |
| Robustness | Meaningful validation errors and unseen-category support | Negative tests and robustness report |
| Versioning | GitHub, experiment tracking, model registry and promotion | PR history, MLflow runs and release lineage |
| Automation | Automated tests, training, packaging and deployment | GitHub Actions workflows and execution logs |
| Infrastructure | At least two VMs: tracking and production/monitoring | Deployment diagram and reproducible service configuration |
| Monitoring | Overall and airline/origin-airport performance, feature drift, alerts | Dashboards, reports and controlled demonstrations |
| Documentation | Technical report, self-assessment, individual peer assessment | Versioned documentation and contribution records |
| Bonus | DVC and/or automated retraining | Reproduction demonstration and gated retraining history |

Checkpoint: **10 November 2026**, including baseline, versioning, automation, containerized training/serving and endpoint registration. Final submission: **11 December 2026**. Checkpoint contributes 5%, final submission 95%. The five core final evaluation dimensions each have 20% weight; CT/DVC are bonus work. Predictive score alone is therefore an inadequate project objective.

### Clarifications to obtain early

1. Exact evaluator fields and their required/optional status, including which operating-carrier field is supplied. BTS reporting and marketing tables can differ.
2. Maximum batch size, payload size, timeout, expected throughput and concurrency.
3. Representation of scheduled times, nulls and numeric identifiers in requests.
4. Network route from the central evaluator to VM2, registration procedure, authentication and TLS requirements.
5. How released labels identify the previously predicted records; request/row IDs would be preferable.
6. Whether, and when, released future rounds can enter retraining. The initial development model must remain based on 2022–2023.
7. Central predictive metric, if one will determine ranking. Use macro-F1 internally meanwhile.
8. What controlled robustness scenarios may involve: missing optional fields, unfamiliar categories or other schema variations.
9. Whether registry aliases documenting staging/production satisfy the rubric's example of stages.
10. The assignment says groups of four, while some listed groups have three members. Confirm the actual team allocation if relevant.

Do not delay repository setup, VM requests, data ingestion or the baseline while these questions are resolved. Avoid building mandatory dependencies on fields whose evaluator availability is unknown.

## 2. Recommended architecture and technology decisions

### Recommended three-VM design and two-VM fallback

**Local development:** exploration, small reproducible data samples, tests, documentation and reviews.

**GitHub-hosted runners:** linting, unit/contract tests, small training checks and container build checks for pull requests.

**VM1 — shared development infrastructure and staging:** MLflow tracking/registry, PostgreSQL metadata database, persistent artifact storage, versioned training data, a restricted self-hosted training runner and the staging inference service. Developers continue to code locally. Start with a persistent filesystem artifact store served through MLflow; add object storage only if operationally useful. Back up both metadata and artifacts. Reserve CPU/RAM for tracking and staging so training cannot starve them. Schedule staging load tests outside heavy training periods.

**VM2 — production:** FastAPI inference container, reverse proxy, persistent local prediction-event buffer and a deployment runner restricted to trusted releases. It hosts no training or general development workloads. Promote the exact image/model digests tested in staging, rather than rebuilding them for production.

**VM3 — monitoring:** Prometheus, Grafana, Alertmanager, monitoring/report jobs, persistent prediction/label storage and host/service probes. Observe both VM1 and VM2. Monitoring remains available when production fails, although it is not itself highly available. Production buffers prediction events durably and forwards them with retries so monitoring outages do not block inference or erase evidence.

**Two-VM fallback:** keep VM1's training, tracking and staging roles; place the monitoring stack and prediction/label storage on VM2 alongside production. Separate Compose projects, credentials, persistent volumes and resource budgets. This preserves staging checks but loses independent monitoring during a VM2 failure. Use a lightweight independent availability probe on VM1 and document the shared failure/resource risks.

Use Docker Compose for service management in either layout. Kubernetes, Kafka, distributed training and a dedicated online feature store are unnecessary initially for this small VM deployment and sequential batch evaluation. Introduce another platform only when a measured need justifies its maintenance cost.

Training and deployment runners initiate outbound connections to GitHub; this helps with the private network, but does not make the inference endpoint reachable by the evaluator. Test evaluator-to-VM2 access separately. Self-hosted runners execute repository code on your infrastructure, so keep public/fork PR tests on hosted runners and restrict internal runners to trusted workflows. See [GitHub runner security](https://docs.github.com/en/actions/reference/security/secure-use).

### Library and tool choices

| Concern | Recommended starting point | Decision rationale / alternative |
| --- | --- | --- |
| Runtime | Python 3.12, subject to wheel compatibility; uv and committed lockfile | Familiar ecosystem; one runtime for local, CI, training and serving |
| Tabular storage | PyArrow/Parquet, partitioned by year/month | Avoid repeated CSV parsing; read only necessary columns |
| Exploration | pandas, NumPy, matplotlib | Transparent inspection and familiar tooling |
| Larger scans | DuckDB if needed | Query Parquet without loading the whole archive into pandas |
| Data validation | Pandera | Explicit table schemas and quality checks; custom checks for temporal eligibility |
| Baseline | scikit-learn dummy classifier and regularized multinomial logistic regression | Establish honest reference points and a fast deployable model |
| Main challenger | LightGBM multiclass classifier | Efficient tabular interactions and categorical support; measure resource cost |
| Optional challenger | CatBoost or XGBoost, one at a time | Useful comparison, but not a reason to maintain several production paths |
| Tuning | Small seeded search; Optuna if manual grids become wasteful | Bound trials and time; retain every result |
| Experiment registry | MLflow plus PostgreSQL | Central traceability and versioned promotion |
| Serving | FastAPI, Pydantic, Uvicorn | Typed request validation and generated contract documentation |
| Tests | pytest, HTTPX/TestClient | Test business rules and training/serving parity |
| Code quality | Ruff, optional mypy | Fast checks; type boundaries where they reduce integration errors |
| Metrics | prometheus-client, node exporter, Prometheus/Grafana/Alertmanager | Service health and visible alerts |
| Drift reports | Evidently, or documented SciPy-based metrics | Evidently accelerates reports; custom metrics remain transparent |
| Data provenance bonus | DVC with storage on VM1/SSH remote | Track large assets without committing them to Git |
| Supply chain checks | pip-audit, Trivy, Dependabot | Dependency/container checks in the release process |

Treat this as a shortlist, not a demand to install everything. Lock a tested combination rather than choosing every newest version. Keep notebook/dev packages out of the serving image. Current FastAPI supports Pydantic request models for validation and API documentation: [request bodies](https://fastapi.tiangolo.com/tutorial/body/).

Request three VMs immediately, with the two-VM fallback explicitly acceptable. Initial sizing hypotheses are VM1 with 4–8 vCPUs and 16–32 GB RAM, VM2 with 2–4 vCPUs and 8–16 GB RAM, and VM3 with 2–4 vCPUs and 4–8 GB RAM. Increase VM3's memory if report jobs require it; in the fallback, VM2 must accommodate monitoring as well as inference. These are estimates, not measured requirements. Benchmark representative monthly data and account for raw archives, Parquet, artifacts, backups and logs before sizing disks. Use CPU training first; a GPU is not a prerequisite.

### Infrastructure setup: common preparation for either layout

Follow these steps in order. Record actual hostnames, addresses, installed versions, owners and verification results in an infrastructure inventory. Commands and configuration files will be implemented later once DEI's OS/network details are known.

1. **Request resources and access.** Ask DEI for three Linux VMs with stable private addresses, persistent storage, administrative access, approved outbound package/GitHub/GHCR connectivity and evaluator access to VM2. Confirm whether DNS, certificates, VPN, institutional backups and VM snapshots are provided. Obtain the evaluator's network source/routing details. Do not assume an inbound public IP is necessary or allowed.
2. **Assign identities and responsibilities.** Use descriptive names such as `flight-dev`, `flight-prod` and `flight-monitor` if permitted. Record mapping to VM1/VM2/VM3, SSH access route, service owner, disk allocation and recovery contact. Use a supported OS image common to the hosts and a compatible CPU architecture for built images.
3. **Establish host access and maintenance.** Configure individual SSH keys and administrative accounts according to DEI policy; separate service/runner accounts from human accounts. Enable time synchronization and use UTC in logs while retaining original flight-local time fields. Agree security update/reboot windows and verify reconnect access before changing firewall rules.
4. **Install and verify the container runtime.** Install Docker Engine, Buildx and the Compose plugin using the OS-specific official repository instructions. Record versions and verify a small container, Compose service and GHCR pull. Configure service startup after reboot and bounded log rotation. Docker daemon access is effectively privileged: account separation alone does not make a runner with full daemon access least-privileged. Prefer rootless/restricted execution where feasible and document any trusted-runner exception. See [Docker installation](https://docs.docker.com/engine/install/ubuntu/).
5. **Prepare persistent storage.** Establish owned host directories or named volumes for database state, MLflow artifacts, raw/prepared data, release manifests, prediction buffers, reports and monitoring history. Keep writable state outside images. Set disk quotas/budgets where practical; reserve space for overlapping releases and buffer growth. Document permissions and never rely on a container's temporary filesystem for evidence.
6. **Define network boundaries.** Containers share a Compose network only within a host; traffic between VMs uses approved private addresses/DNS, not Compose service names. Keep database ports internal to their host's container network wherever possible. Restrict host-published metrics/ingestion ports to the appropriate source hosts and bind application backends to loopback/private interfaces behind a proxy. Verify rules from another VM: Docker port publication can interact with host firewall rules unexpectedly. See [Docker firewall behavior](https://docs.docker.com/engine/network/packet-filtering-firewalls/).
7. **Plan secrets and TLS.** Keep database passwords, registry credentials, ingestion credentials and private keys outside Git and images. Use protected environment/host secret files or an approved secret facility. Expose the production proxy on the institutional route using TLS if required; protect tracking and monitoring interfaces through authenticated private access. Choose one proxy, such as Nginx or Caddy, based on DEI certificate provisions. Record rotation/expiry procedures and avoid opening backend ports merely for convenience.
8. **Set resource and startup policies.** Define CPU/RAM limits for containers and training jobs, model thread caps, restart policies and application readiness checks. Verify that chosen Compose settings actually enforce limits. Reserve resources for tracking/staging on VM1 and for inference on VM2. Set dependency retries: container start order alone does not prove PostgreSQL or the model is ready.
9. **Create infrastructure source boundaries.** Plan versioned per-host Compose definitions, shared service definitions, environment examples without secrets, proxy configuration, dashboard/alert provisioning and recovery instructions under `infra/`. Environment-specific files change addresses and credentials, not model behavior or artifact identity. Keep staging prediction data and dashboards distinct from production.
10. **Define backup and recovery targets.** Agree an initial target, for example daily backups with at most 24 hours of backup-related data loss and same-working-day recovery, then adjust to institutional capabilities. Prediction buffering can require a stricter target during evaluation rounds. Use database-consistent backups, artifact manifests/checksums and a backup copy outside the originating VM. Snapshots supplement these rather than replacing application-consistent backups. Restore into a separate location and prove that experiments, artifacts and prediction records remain usable.

### Three-VM setup: recommended path

**Step 1 — Establish VM1 tracking and data services.** Start PostgreSQL with persistent storage and a dedicated MLflow database/user. Start MLflow with a database-backed registry and a persistent artifact directory configured for server-proxied artifact access. Training clients should use its service endpoint; VM2 should not depend on VM1's local filesystem paths. Protect access through the private proxy and verify creating an experiment, logging/downloading an artifact, registering a version and restoring a backup. Keep operational prediction storage separate from the MLflow database.

**Step 2 — Establish reproducible training on VM1.** Place immutable source/prepared data and manifests in persistent storage; configure a DVC remote here only when that bonus is introduced. Install a training runner with explicit labels such as `flight-training`. Restrict it to trusted workflows with minimal required credentials. Run one training job at a time initially, inside the pinned training container, with bounded CPUs/RAM and read-only data inputs where possible. Verify the run records its source/data/image identity and can upload artifacts to MLflow. Do not grant it production deployment credentials.

**Step 3 — Deploy staging on VM1.** Create a separate Compose project with its own proxy/listening address, configuration, prediction buffer and staging identifiers. Deploy a candidate inference image by digest, including the pinned complete predictor. Provide a restricted staging deployment runner/account; distinguish it from training routing even if both share the VM. Test readiness, exact `/classify` contract, batch order, unknown categories, malformed inputs and serialization parity. Run load tests without concurrent heavy training; staging timings are useful checks, not proof of VM2's capacity.

**Step 4 — Deploy production foundations on VM2.** Create the inference/proxy project, a persistent local event spool and release-manifest directory. Configure a production deployment runner or deployment agent restricted to trusted release operations and read-only image pulls where possible. Avoid a general-purpose runner accepting PR jobs. If it needs Docker daemon privileges, explicitly treat the runner as host-privileged and limit which workflows can route to it; do not call its full Docker access least-privileged. Make liveness/readiness and metrics reachable through the appropriate private route while exposing `/classify` only through the evaluator-approved proxy route. Verify model startup without a live connection to MLflow.

**Step 5 — Establish VM3 monitoring services.** Create separate persistent volumes for Prometheus, Grafana and Alertmanager, plus a prediction/label database and report artifacts. Use a separate PostgreSQL service here for structured event/label storage if selected; it is not the MLflow database. Provision Grafana data sources, dashboards and alert rules from Git. Choose initial retention based on disk estimates, for example 15–30 days of detailed scrape history with longer-lived compact evaluation reports/events as required by the project. Protect the dashboards and keep internal service ports private.

**Step 6 — Connect host/service measurements.** Install node exporters on all hosts, restricted to VM3 access; expose API metrics privately on VM1/VM2. Configure VM3 scrape targets using stable addresses. Add an HTTP readiness probe through the production proxy to test the service path, not just the container process. Route Alertmanager to a team-approved destination and verify a test alert. Monitor VM3 itself; an optional small VM1 external probe can detect a VM3 outage, but does not constitute redundant monitoring. Ensure authorized notification routing is configured during implementation rather than assumed.

**Step 7 — Connect durable prediction forwarding.** Have inference append an event to a bounded local persistent spool without depending on synchronous VM3 connectivity. A separate forwarder sends batches to an authenticated VM3 ingestion service; the API does not connect directly to the remote database. Assign stable event IDs, acknowledge only durable ingestion, retry with backoff, deduplicate centrally and delete local acknowledged events according to retention policy. Preserve request ID and row index to distinguish duplicate input records. Monitor queue depth, oldest pending event, forwarder errors and spool disk. If storage fills, follow an explicit policy—alert and, if durable prediction evidence is mandatory, return a meaningful service error rather than silently discarding records. Normal monitoring outages should not interrupt inference while capacity remains available.

**Step 8 — Add monitoring and label processing jobs.** Schedule short data-quality/drift jobs and label-triggered performance reports on VM3. Keep sufficient CPU/RAM for scraping/dashboard services; chunk large input processing. Match labels idempotently to original production events, and maintain separate staging/test datasets. Give CT only a restricted route to request a training workflow on VM1 after the agreed gates, rather than giving monitoring credentials to overwrite production.

**Step 9 — Wire staging-to-production automation.** CI runs on GitHub-hosted runners; trusted full training runs on VM1. Register and package a candidate, push its immutable GHCR digest, deploy it to staging, execute gates and emit a manifest linking candidate, test results and release identity. The VM2 workflow consumes that exact digest/manifest, verifies them and performs the rollout. Use separate GitHub environments/secrets for staging and production; configure concurrency and repository access controls. Human review can supplement early releases, but demonstrate automatic promotion for releases passing the documented gates as required by the assignment's automation objective.

**Step 10 — Verify reachability and register.** Check outbound runner connections, private MLflow/artifact access, VM3 scraping/ingestion and central evaluator reachability independently. Send a known batch over the actual evaluator-facing route and verify response order, event durability and release version. Register the endpoint only after this path works; retain the registration confirmation and test evidence.

**Step 11 — Rehearse failures and restoration.** Stop staging and prove production remains healthy. Simulate a bounded heavy training job and verify VM1 tracking/staging remain responsive under limits. Stop VM3 and verify VM2 serves and buffers events, then restart VM3 and prove replay causes no losses/duplicates. Stop VM2 and verify VM3 reports the outage; this does not provide automatic failover. Exercise a failed candidate rollout and rollback, reboot each host to verify startup, and restore database/artifact/event backups in a separate test location.

**Three-VM acceptance gate:** the same staged release runs in production; training and monitoring are separate from production resource contention; outages generate evidence; event delivery survives a monitoring interruption; backup restoration and rollback are demonstrated. VM1, VM2 and VM3 remain individual points of failure for their respective roles, so do not describe this topology as high availability.

### Two-VM setup: fallback path

Use the common preparation above, then follow this sequence. The fallback is a deliberate architecture choice, not permission to omit staging or monitoring.

1. **Keep VM1's role intact.** Set up MLflow/PostgreSQL/artifacts, versioned data, trusted training runner and an independently named staging project exactly as in three-VM steps 1–3. Limit training resources and serialize staging load tests with training.
2. **Establish VM2 production first.** Create the proxy/inference service, durable event spool, pinned release manifests and trusted deployment runner. Measure its normal and peak usage before assigning monitoring budgets. Preserve enough RAM for the proposed blue/green rollout or select the documented controlled-restart alternative.
3. **Add a separate monitoring project on VM2.** Place Prometheus/Grafana/Alertmanager, event/label storage and monitoring jobs in their own Compose project with distinct networks, credentials, volumes and retention. Cross-project connections must be explicitly configured; containers do not share networks automatically. Use a shared private network or restricted host endpoints only for the necessary API metrics/ingestion paths. Do not bind the database publicly.
4. **Use the same buffering contract locally.** VM2's forwarder delivers to the local monitoring ingestion service, with durable acknowledgement, retries, stable IDs and deduplication. Monitoring containers may restart without stopping inference. Host failure still takes out both the API and its local spool, which is why off-host backups and promptly persisted evidence matter.
5. **Protect inference capacity.** Reserve production CPU/RAM/disk; constrain reporting and monitoring jobs, limit scrape cardinality/retention, and schedule heavy reports outside expected evaluation windows. Prevent logs/Prometheus data from consuming the event spool's reserved space. Test worst-case report generation while scoring a representative batch and record latency/memory impact.
6. **Provide independent basic availability checks on VM1.** A lightweight scheduled HTTP probe checks VM2 through its actual service route and records failures outside VM2. A team-approved notification route independent of VM2 is needed to alert during a host outage; an alert rule hosted solely on VM2 cannot fire while that host is down. This probe supplements, rather than replaces, the full monitoring stack. Account for VM1's own failure risk.
7. **Keep promotion unchanged.** Train/register and stage on VM1; run gates; deploy the exact tested digest to VM2. Use the same release manifest, environment separation, concurrency controls, registration procedure and rollback test as the recommended layout. Do not move staging onto production merely to simplify a workflow.
8. **Back up VM2 state outside VM2.** Back up event/label data, dashboards, reports and required monitoring configuration/history to an approved external location or VM1 as an initial separate-host copy. Keep a further institutional/offsite copy when available. Backups on the same failing disk are not recovery protection.
9. **Exercise the fallback's specific failure cases.** Stop only monitoring containers and show inference continues with event buffering. Run a report alongside inference and validate resource limits. Stop VM2 and prove the VM1 availability probe records the outage. Restore VM2's production and monitoring state, reconcile event/label data, verify the release digest and resume evaluation. Explain any interval for which detailed metrics or unbacked events were lost.
10. **Document the tradeoff explicitly.** Two VMs satisfy the minimum architecture requirement and preserve the release process, but production and monitoring share host failure, disk and resource risks. The independent VM1 probe provides coarse outage evidence, not full dashboards or failover. Keep bonus CT workloads on VM1, never on production.

**Two-VM acceptance gate:** staged releases promote reproducibly; monitoring restart does not break inference; resource contention is measured/controlled; a VM2 outage is detectable from VM1; off-host restoration and rollback are demonstrated with documented residual risks.

### Switching between layouts without changing the predictor

If VM3 becomes available later, provision its monitoring/event services first, back up VM2's monitoring state and copy/restore it to VM3 in a consistent snapshot. Switch event delivery at a recorded cutoff: retain/replay pending spool events with the same IDs and reconcile counts before removing the old ingestion store. Change scrape/dashboard endpoints and verify alerts, label joins and history. Retain the old store read-only for a short reconciliation period. Move monitoring credentials and restrict the new network flows; the inference model digest and evaluator endpoint remain unchanged.

If consolidating from three VMs to two, first benchmark VM2 capacity and reduce monitoring retention/workload if necessary; do not assume consolidation will fit. Restore VM3's state on VM2, apply the same recorded-cutoff and deduplication procedure, enable the VM1 external probe, verify recovery and only then retire VM3 services. In either direction, document the migration and evidence gaps; migration is infrastructure work, not a reason to retrain a model.

## 3. Step 1 — Establish the prediction contract and repository

**Decision:** define prediction time as immediately before scheduled departure, using a minimal field set guaranteed by the evaluator. Each feature needs an explanation of its availability then. A column's presence in a historical CSV is not evidence that it existed at prediction time.

Write a data dictionary and short architecture decision records covering prediction time, split strategy, class mapping, category encoding, model selection and rollout. Each record should identify alternatives, chosen approach, evidence and consequences.

Use a dedicated GitHub repository with short-lived branches, small PRs and a protected main branch. Require checks and review where the repository's plan/settings allow them. A private/shared repository is acceptable under the assignment and simplifies runner exposure. Track genuine progress; do not fabricate commits for grading evidence.

Planned organization:

| Location | Responsibility |
| --- | --- |
| `src/flight_delay/data/` | Ingestion, normalization, eligibility, schema validation |
| `src/flight_delay/features/` | Pure feature transformations and fitted feature state |
| `src/flight_delay/training/` | Splits, model fitting, tuning, evaluation |
| `src/flight_delay/serving/` | API schemas, loading, batch inference |
| `src/flight_delay/monitoring/` | Prediction records, label matching, drift/performance reports |
| `configs/` | Versioned features, training, splits, gates and monitoring settings |
| `tests/` | Unit, integration, contract and robustness fixtures |
| `notebooks/` | Exploration and readable experiment narratives |
| `infra/` | Container definitions, Compose, proxy and monitoring provisioning |
| `.github/workflows/` | CI, training, release, deployment and monitoring workflows |
| `docs/` | Decisions, data dictionary, model card, report and runbooks |

Large raw data, local environments, credentials, generated logs and model binaries stay out of ordinary Git. Commit configuration, manifests, small safe fixtures, lockfiles and optionally DVC pointers. Do not create this structure until implementation begins.

**Completion condition:** everyone can explain the contract, locate ownership boundaries and reproduce the intended development environment.

## 4. Step 2 — Acquire and validate the 2022–2023 data

Use the [BTS download source specified in the assignment](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ). Its interactive field page could not be accessed through the research tool during planning; validate the exact table and field dictionary during acquisition. Download all required months from one consistent table. A manifest must record source/table, selected columns, year/month, download time, file size and checksum. If downloads are manual, automate their validation and subsequent processing; investigate approved bulk retrieval before attempting browser scraping.

Preserve immutable source archives. Normalize into typed Parquet partitions, and produce a quality report with counts before/after every filter. Do not infer schema separately for each monthly file.

Eligibility requires cancelled = false, diverted = false, finite valid arrival delay. Keep negative delays: early flights are on time. Exclude missing targets instead of imputing them. Treat unknown/missing cancellation or diversion flags explicitly rather than silently assuming eligibility.

The cancellation/diversion fields may be used to define the retrospective population, but must not become predictor inputs. This is a model conditional on completed, nondiverted flights; it is not a cancellation-risk system.

Separate labels and predictor views immediately. Preserve a record key and raw-source provenance outside the feature matrix. Check duplicate flight keys and investigate conflicting records; do not remove duplicate feature vectors because distinct flights can have identical legal inputs. Flag unexpectedly repeated files and cross-partition duplicates.

### Post-flight outcomes are labels, not predictor inputs

Post-flight information is necessary to establish the ground truth. Its legitimate use as the training target or evaluation outcome is distinct from using it as a predictor. Supervised training pairs each historical flight's audited pre-scheduled-departure inputs (`X`) with its eventual delay-severity label (`y`). The label need not be known at prediction time; it must be known when that record is used for supervised training or performance evaluation.

| Information | Permitted role |
| --- | --- |
| Schedule, operating airline, airports and distance | Predictor inputs, subject to pre-scheduled-departure availability and evaluator coverage |
| Recorded arrival delay (`ARR_DELAY`) | Construct the target and establish evaluation ground truth; never include in `X` |
| Actual departure delay, taxi time, actual flight duration and delay causes | Excluded from predictor inputs; may be retained separately for documented retrospective diagnostics |
| Cancellation/diversion flags | Apply the assignment's retrospective eligibility rules; never include in `X` |

For example, a flight scheduled to depart at 10:00 eventually arrives 72 minutes late. Its training example contains only legal information available before 10:00, paired with the target `severe_delay`. This is valid supervised learning. Feeding the 72-minute arrival delay, actual departure delay, or a derived component containing those outcomes into the predictor would leak information unavailable at the prediction cutoff.

Prefer BTS's valid recorded `ARR_DELAY` as the authoritative target source instead of reconstructing delay from scheduled and actual clock times, which introduces time-zone, overnight and date-boundary complications. Derive the fixed labels directly: below 15 minutes → `on_time`; at least 15 and below 60 → `moderate_delay`; at least 60 → `severe_delay`. Negative arrival delays remain on time. Exclude invalid/missing arrival delay and ineligible flights according to the rules above; do not invent labels for them.

Training labels may supervise H-tests, class-conditioned plots, LDA and supervised feature selection within the appropriate training fold. They do not become predictor columns. Held-out labels may be used to score frozen transformations/models, but must not fit scalers, projections, encoders or feature selectors. Development validation scores may guide the documented choice of alternatives; the protected final holdout remains outside that selection process.

In deployed evaluation, store the original pre-departure prediction and release identity, wait for the corresponding arrival outcome to be released, derive its label, and compare against that stored prediction. Do not rescore the flight after receiving its outcome and present the result as the original prediction. Delayed labels also cannot enter historical aggregate features before their actual availability cutoff. Section 11 specifies persistence, matching and coverage checks.

Report null rates, row counts, date ranges, class balance, category counts and target distributions by month, operating airline and origin airport. Inspect rare severe-delay cases and very long delays without removing them merely because they are difficult.

For memory efficiency, select columns early, use appropriate integer/category types and scan partitions. If exploratory sampling is necessary, sample across months and relevant groups with a fixed seed and retain natural class balance in evaluation. Record sampled IDs. Do not use a tiny arbitrary subset as the final evidence base.

**Completion condition:** the same inputs and configuration produce the same eligible records, target labels, manifest and quality report.

## 5. Step 3 — Enforce leakage prevention

**Prediction-time boundary:** exclude from predictor inputs any information generated or first available after the prediction cutoff. The assignment requires availability before **scheduled departure**, which is stricter than availability before actual takeoff. Actual departure time/delay and later taxi, flight, arrival and delay-cause observations must therefore never enter the training feature matrix or serving feature transformations, even when present in historical records. Scheduled arrival time is a different case: it describes a future event but may already be known before departure. Audit when information becomes available, not merely when the described event occurs.

### Candidate field audit

Names below are BTS-style candidates to verify against the actual selected table and evaluator schema.

| Feature family | Candidate fields | Treatment |
| --- | --- | --- |
| Calendar | `FL_DATE` | Date-derived month/day/weekday; future dates must work |
| Operating airline | `OP_UNIQUE_CARRIER` or table equivalent | Categorical; audit reporting versus operating definitions |
| Airport/route | `ORIGIN`, `DEST`, airport IDs | Categorical; choose one canonical representation per identity |
| Schedule | `CRS_DEP_TIME`, `CRS_ARR_TIME`, `CRS_ELAPSED_TIME` | Known schedule candidates; validate availability and time conventions |
| Distance | `DISTANCE` | Numeric; check nonnegative values and evaluator availability |
| Flight identifier | `OP_CARRIER_FL_NUM` or table equivalent | Optional categorical feature; assess memorization and future utility |
| Outcomes | `ARR_DELAY`, `ARR_DELAY_NEW`, arrival delay flags/groups | Label construction/audit only; prohibited predictor inputs |
| Actual operations | `DEP_TIME`, `DEP_DELAY`, actual arrival, wheels, taxi, actual elapsed/air time | Exclude: cannot assume available before scheduled departure |
| Delay causes | Carrier/weather/NAS/security/late-aircraft delay fields | Exclude: retrospective outcome explanations |
| Disruptions | `CANCELLED`, `DIVERTED`, cancellation/diversion details | Eligibility/audit only, excluded from model |
| Aircraft | Tail number | Exclude initially; assignment-time availability and payload inclusion are uncertain |

Use an explicit predictor allowlist. Do not select all numeric columns or simply drop the target. Tests must prove that adding/changing outcome fields cannot alter predictions. Labels should never be visible to serving transformations.

All fitted operations belong inside the fold's training process: imputation, scaling, category dictionaries, rare-category grouping, supervised selection, calibration and any historical statistics. Validation/test rows receive transform/predict only. scikit-learn documents pipelines as a practical defense against these mistakes: [common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html).

### Historical aggregates and external data

Start with static schedule features. Later consider airline/airport/route historical delay rates only if they can be reproduced at inference. For each prediction, an aggregate may use only labels actually available before that prediction's cutoff. A simple shift by one row is insufficient when labels arrive late or flights finish later.

A safe first aggregate experiment uses a versioned historical table computed from the training period and frozen for its validation/deployment interval. For training examples, construct earlier-window or temporal out-of-fold statistics; using their own labels still leaks even if validation uses a frozen table. Smooth small groups toward parent/global rates, store observation counts and define fallbacks. Package the lookup with the model.

Do not derive congestion from the current request batch: central batches are arbitrary and may contain future or incomplete schedules. A schedule-density feature needs a separately available schedule snapshot. Do not add observed future weather. Any weather extension needs forecasts issued before departure, archived issue times, a reliable inference source and explicit evaluator compatibility. Defer both extensions until the core system is complete.

**Completion condition:** every feature has a documented availability argument, every learned transformation is fitted on training data only, and every lookup has point-in-time provenance.

## 6. Step 4 — Design chronological validation before modeling

Random stratified train/test splitting does not reflect future-month deployment. Use calendar cutoffs and whole days/months, not row-count slices, so simultaneous flights are not split arbitrarily.

Proposed initial development windows:

| Fold | Train | Validate |
| --- | --- | --- |
| A | January–December 2022 | January–March 2023 |
| B | January 2022–March 2023 | April–June 2023 |
| C | January 2022–June 2023 | July–September 2023 |
| Final holdout | Excluded from all tuning | October–December 2023 |

After selecting features, algorithm and hyperparameters, fit on January 2022–September 2023 and evaluate the frozen choice once on the holdout. Any calibration/early stopping must use earlier development windows, not the final holdout. If holdout results expose a serious flaw and guide revisions, disclose that it has become development data and weaken claims accordingly.

Then optionally refit the chosen procedure on all eligible 2022–2023 data for initial production. Clearly distinguish the reported held-out model from the final refit: the refit has no independent local 2023 holdout. First centralized future rounds provide prospective evidence. Never silently tune repeatedly against the same future round.

Inspect each fold's class/group coverage and note seasonality limitations. Add category-holdout stress tests for unseen airlines/airports; these supplement chronological evaluation. Where features depend on earlier labels, enforce label-availability gaps appropriate to the aggregate design. Repeated routes across time are expected for this use case, not automatically leakage.

**Metrics:** macro-F1 as the provisional primary metric; per-class precision/recall/F1 and support; multiclass and per-class ROC-AUC; severe-delay recall and average precision; balanced accuracy; confusion matrix; and accuracy as context. Record log loss if probabilities are used internally. Fix class ordering explicitly. Report month-level and operating-airline/origin-airport breakdowns plus sample counts. Macro-F1 alone does not ensure severe-delay usefulness.

Use day-level block bootstrap or another justified temporal uncertainty estimate when comparing close candidates. Independent-row bootstrap can understate uncertainty because weather/disruption creates correlated flights. For tiny groups, report counts and uncertainty rather than unstable rankings.

### ROC-AUC and precision–recall analysis

ROC curves show the tradeoff between true-positive rate and false-positive rate as a class-score threshold changes. ROC-AUC measures ranking discrimination across thresholds; it does not measure calibration or performance at the deployed decision rule. Compute it from held-out class probabilities, never integer class predictions. Preserve the exact correspondence between probability columns and the explicit class labels; verify that multiclass probabilities are finite and sum to one.

For each chronological validation fold and the final holdout, produce:

1. **One-versus-rest (OvR) curves and AUC for each class:** on-time versus the other classes, moderate delay versus the others, and severe delay versus the others. Display class support and the diagonal chance-ranking reference.
2. **Macro OvR AUC:** an equally weighted average of the three class AUCs, so the largest class does not dominate the summary. Also report prevalence-weighted OvR AUC as supplementary context. Even macro OvR remains sensitive to the composition of each class's rest group.
3. **Macro one-versus-one (OvO) AUC:** a supplementary pairwise discrimination summary, less affected by class imbalance than macro OvR. Keep the chosen conventions identical across candidates. These are evaluation strategies and do not require training separate OvR/OvO classifiers.
4. **Per-class precision–recall curves and average precision (AP):** emphasize severe delay, with prevalence as the reference baseline. A favorable ROC-AUC can coexist with poor precision when severe cases are uncommon. Name AP explicitly rather than treating it as identical to trapezoidal area under a PR curve.
5. **A common comparison table:** model/feature variant, macro-F1, macro OvR AUC, macro OvO AUC, severe-class AUC/AP/recall, log loss, training time, peak memory and inference latency. Include fold-level results and uncertainty, not just a pooled score.

Overlay curves for a small number of finalists on the same records and temporal window. Use the same day-level bootstrap samples for paired AUC differences; report invalid replicates when required classes are absent. Do not average fold predictions into a single curve without explaining that scores come from different fitted models. Prefer separate fold curves and a clearly defined summary.

For airline/airport monitoring, compute class-specific ROC-AUC only when the labeled window contains sufficient positive and negative examples. Mark undefined metrics as unavailable, never zero; report supports and coverage. A multiclass summary requiring all three classes should be unavailable if a class is absent. Avoid comparing subgroup AUC changes without also inspecting population composition and uncertainty.

Threshold experiments belong on development validation windows. Independent OvR thresholds can assign several classes or none, so they do not define a complete three-class decision policy without conflict-resolution rules. Keep argmax as the initial serving policy; assess any alternative with macro-F1, confusion matrices and severe-delay precision/recall before freezing it. ROC analysis uses internal probabilities and does not change the required API response.

Reference: [scikit-learn ROC-AUC documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_auc_score.html).

**Completion condition:** a versioned split specification and metric protocol exist before the first comparative experiment.

## 7. Step 5 — Engineer and select features

### Initial feature set

Use operating airline, origin, destination, scheduled departure time, month, weekday, distance and scheduled elapsed time where supplied. Add a route category and scheduled arrival time as controlled ablations. Calendar fields should derive consistently from `FL_DATE`; avoid contradictory duplicate calendar columns supplied by clients.

Convert HHMM to minutes from midnight with explicit parsing of integers, numeric strings and leading zeros. Verify BTS/evaluator handling of `2400`; never treat HHMM as decimal hours. Reject impossible minute components. Origin and destination clock times are local to different airports; scheduled arrival minus scheduled departure is not flight duration. Prefer `CRS_ELAPSED_TIME`. Time zones and overnight boundaries require airport/timezone metadata if actual timestamp arithmetic is later introduced.

For logistic regression, use cyclical sine/cosine time-of-day and month representations when helpful, scale numeric variables, and one-hot encode nominal categories with unseen-category handling. For trees, numeric time buckets and native categories can be compared without forcing scaling. Category strings/IDs must not acquire arbitrary numeric ordering accidentally.

Persist fitted mappings and use the same implementation at inference. Unknown category handling must be deterministic and independent of the batch. Include an explicit missing-category policy. LightGBM currently supports training-aligned pandas categories and treats unseen categories as missing; validate that behavior in the locked environment: [categorical support](https://lightgbm.readthedocs.io/en/latest/Advanced-Topics.html).

### Lab 3-style exploratory and feature-engineering workflow

Reuse the investigative approach from `PL/L03/MLRecapAssignment.ipynb`, adapting it to three classes, nominal categories, chronological evaluation and inference-time availability. Separate exploratory evidence from demonstrated predictive improvement. A legal feature can be statistically associated with delay without improving a future-period model.

**Apply the availability allowlist before feature engineering.** Build the predictor view exclusively from audited pre-scheduled-departure fields before scaling, correlation screening, H-tests, PCA, LDA or derived-feature construction. A transformation cannot make a prohibited field legal: do not include post-departure measurements indirectly through ratios, components, missingness indicators, encodings or feature selection. Supervised methods may use the training target as supervision, but must not include outcome fields as predictor columns or use held-out labels to fit/select transformations. Preserve outcome and eligibility fields separately for their already-defined label/audit purposes.

Establish the protected final holdout before target-informed exploration. Perform initial plots and hypotheses on the first training window. Within comparative experiments, fit all learned transformations and supervised selection independently on each fold's training portion; later windows receive transform/predict only. Use development validation results to select alternatives, and leave final-holdout plots until the final evaluation. Avoid repeating Lab 3's scaling-before-splitting and full-dataset supervised screening patterns.

| Analysis | Planned application | Interpretation and safeguards |
| --- | --- | --- |
| Violin/distribution plots | Compare distance and scheduled duration across the three classes; show month and major-group variations | Show counts and quantiles; use deterministic bounded plotting samples for large data; preserve relevant extremes and record any display clipping |
| Time-of-day plots | Plot class proportions by departure-hour bucket, weekday and month | Time is circular; 23:55 and 00:05 are neighbors. Raw HHMM arithmetic and a single linear correlation can mislead |
| Numeric correlation matrix | Pearson and/or Spearman correlation among legal numeric features | Inspect redundancy and nonlinear limitations. Do not correlate arbitrary numeric airline/airport codes as meaningful quantities |
| Categorical exploration | Class proportions and counts by operating airline, origin, destination and route | Show sparse-group support and uncertainty; these charts are diagnostics, not ready-made target encodings |
| Kruskal–Wallis H-test | Compare each legal numeric feature's distributions across all three classes | Detects distribution differences, not necessarily a simple median shift; dependence and unequal shapes affect interpretation |
| Normalization/scaling | Compare standard scaling and, if skew/outliers justify it, robust scaling for linear models/PCA/LDA | Fit scaler and imputer on training only; tree models usually need no scaling; preserve a reversible interpretation of units |
| PCA | Explore numeric-feature covariance and compare reduced numeric representations | Unsupervised variance retention is not predictive relevance; fit only on training data |
| LDA | Explore supervised separation and test reduced numeric representations | Fit using training labels only; apparent training separation is not evidence of future generalization |

**H-test protocol:** specify the tested feature list, handle missing values explicitly, report H-statistic, adjusted p-values and a documented effect-size measure, and inspect plots alongside results. Use false-discovery-rate correction across the screening tests; post-hoc pairwise comparisons, if needed, also require correction. With millions of flights, tiny effects can become significant. Flights sharing dates/disruptions are dependent, so nominal test p-values should be treated as exploratory evidence rather than definitive independent-sample inference. Do not select solely by `p < 0.05` or exclude a feature simply because a univariate test misses an interaction.

**PCA experiment:** begin with eligible continuous features after train-fitted imputation/scaling. Keep airline/airport/route categorical features in a separate encoding branch and concatenate them with the components. Cyclical time components can enter the numeric branch if justified. Compare a small preregistered component-count/variance-retention set, log scree plots and loadings, and select on temporal validation. A Kaiser eigenvalue-above-one rule can be an exploratory heuristic on standardized inputs, but not the sole selection criterion. If PCA is extended to a large sparse one-hot matrix, evaluate an appropriate alternative such as TruncatedSVD and explicitly recognize that its objective differs from centered PCA.

**LDA experiment:** start with a modest legal numeric feature set, train-fitted scaling/imputation and a supervised projection, while retaining categorical features in their separate branch. With three classes, the number of discriminant components is at most `min(2, number_of_input_features)`. Plot the one- or two-dimensional representation and inspect held-out class overlap. Compare suitable regularization where covariance estimates are unstable, using a solver that supports the intended transformation; do not assume every shrinkage/solver combination supports dimensionality reduction. LDA's linear and shared-covariance assumptions may not capture flight-delay interactions. See [scikit-learn LDA documentation](https://scikit-learn.org/stable/modules/generated/sklearn.discriminant_analysis.LinearDiscriminantAnalysis.html).

Compare these controlled alternatives on identical folds: full legal features with model-appropriate preprocessing; statistically informed reduced features; PCA numeric components plus categorical features; LDA numeric components plus categorical features; and original-feature tree models. Where practical, use the same downstream classifier to isolate the effect of a transformation. Fit feature screening and projection inside each fold; log selected variables/component counts per fold and assess stability.

Produce a versioned EDA report/notebook with plots, hypotheses, missingness/class/group summaries, H-test results and limitations, scaling decisions, PCA loadings/scree plots, LDA projections, and temporal model comparisons including ROC/PR curves. Save key artifacts to MLflow and move accepted transformations into the shared production package. Keep PCA/LDA only if they provide a repeatable predictive or operational benefit; the goal is justified decisions rather than applying every technique by default.

### Selection sequence

1. **Availability filter:** remove illegal, unavailable or operationally expensive fields first.
2. **Quality/redundancy filter:** assess constants, missingness, duplicate identities and near-unique identifiers on training data. Do not blindly remove rare but important groups.
3. **Interpretable reference:** fit the logistic baseline and inspect coefficients after suitable scaling/encoding.
4. **Tree challenger:** inspect importance as a diagnostic, not proof of causality. High cardinality and correlated fields can distort rankings.
5. **Validation permutation importance:** permute raw feature groups through the full predictor on temporal validation folds. Group one-hot outputs and related identity fields; assess interactions and correlation limitations.
6. **Ablation experiments:** compare schedule-only, schedule+airline/airport, route, calendar, flight number and optional historical aggregates. Use identical folds and budgets.
7. **Stability/cost decision:** retain features with repeatable benefit, acceptable subgroup behavior and simple inference requirements. Prefer a smaller model if gains are within uncertainty.

Compute statistical screening only on training folds. With millions of records, tiny effects can produce small p-values, so use effect size and predictive validation. Avoid global supervised selection and repeated selection on the final holdout. PCA is not the default for mixed tabular/categorical features: it complicates explanations and monitoring and may discard relevant minority-class structure. SHAP is optional for a bounded diagnostic sample after the modeling process is reliable.

**Completion condition:** a feature decision table records legality, preprocessing, ablation results, subgroup effects, latency and keep/drop rationale.

## 8. Step 6 — Develop models within a fixed budget

### Experiment ladder

1. Dummy majority-class classifier: establishes how misleading accuracy can be.
2. Multinomial logistic regression: regularization and unweighted versus class-weighted comparisons. If full fitting is expensive, consider an SGD log-loss classifier as a measured alternative.
3. LightGBM multiclass: bounded depth/leaves, learning rate, minimum leaf size, regularization and early stopping on temporal validation only.
4. One optional challenger: CatBoost for categorical-heavy data or XGBoost histogram trees for ecosystem familiarity. Benchmark before committing to it.
5. Optional ordinal comparison: because classes are ordered, two threshold models for delay ≥15 and ≥60 can be explored. They need consistent probabilities and more calibration/maintenance; they are not the initial production choice.

A single decision tree is useful for interpretation. A large random forest can be costly at this scale; use only a bounded comparison if its value is clear. Neural networks and LLMs have no established benefit for this structured classification problem within the assignment's resource constraints.

Use a small deterministic exploratory sample, then larger/full data for finalists. An initial 15–30 bounded tuning trials for the main challenger is reasonable, subject to measured VM cost. Fix CPU/thread limits and log runtime/peak memory. Abort unsuitable configurations early. Compare on the same validation protocol.

Class weights must derive from each training fold. Try no weighting first, then moderate weighting; inspect false alarms and severe recall. Do not resample validation/test data. Avoid naive SMOTE across encoded airport/airline IDs because interpolated categories need not describe possible flights. Multiclass sample/class weights are more appropriate than blindly reusing a binary `scale_pos_weight` recipe.

If decision thresholds are tuned, use development validation data and persist the decision policy. Argmax of three class probabilities is the initial transparent policy. Calibrate only if probabilities materially support decisions or diagnostics; class weighting and calibration can interact.

### MLflow evidence

Each run records commit SHA, clean/dirty source status, source and prepared data hashes, split specification, feature/config versions, lockfile/training image identity, model parameters, seed/thread count, runtime/memory, metrics by fold/class/group, and artifact location. Log quality reports, confusion matrices, feature-selection results and the complete preprocessing/model package. Autologging is helpful but does not replace explicit data/split provenance.

Use registry version tags and aliases such as `candidate` and `champion`, with explicit staging/production promotion history. MLflow's traditional stages have been deprecated since 2.9; its current workflow recommends aliases/tags. Explain this implementation against the rubric: [model registry workflow](https://mlflow.org/docs/latest/ml/model-registry/workflow/).

Resolve mutable aliases into immutable versions during release. A serving restart must not silently fetch whichever model an alias now points to. The release manifest ties source SHA, data hash, MLflow run/version, pipeline/schema version and image/artifact digests together.

**Completion condition:** the selected model has a reproducible lineage and a documented reason to prefer it over the baseline.

## 9. Step 7 — Implement a robust inference service

The public response must match the assignment: `classifications` containing only `on_time`, `moderate_delay`, or `severe_delay`, one per instance in the same order. Do not replace BTS input names with a client-facing engineered feature vector. Keep probabilities, debug information and model versions in internal records or headers rather than changing the required body.

Load a versioned complete predictor once at startup. It includes normalization, feature generation, fitted encoders/imputers, optional lookups, model and class mapping. Offline scoring and the API invoke that same package. Do not fit any transformation on requests or require access to MLflow for every prediction.

Validate envelope type, `instances` type, per-record fields/types, dates/times, finite numeric values and sensible ranges. Required fields depend on the evaluator contract. Make genuinely optional features optional with documented imputations; do not invent silent defaults for missing mandatory inputs. Unknown airlines/airports are valid categories, not validation failures.

Proposed batch policy: reject the entire malformed batch with a structured 422 response identifying row indices and fields. Empty batches return an empty classification array unless the evaluator specifies otherwise. Apply a documented payload/batch limit only after agreeing evaluator expectations; use 413 for excessive payloads. Additional unused raw fields can be ignored while model inputs remain allowlisted. Log unexpected fields so schema changes are visible.

Use vectorized batch transforms and bounded internal chunks where necessary. Predictions for a record must be identical whether scored alone, in another batch, or after a batch-order permutation. Do not deduplicate input records or sort them without restoring exact original positions. Test repeated identical records too.

Expose liveness, readiness and Prometheus metrics separately. Readiness requires the model and preprocessing artifacts to load successfully. Fail startup on incompatible/missing artifacts instead of serving unreviewed fallback predictions. Limit workers based on measured memory because each process may load its own model; cap model threads to avoid CPU oversubscription.

**Completion condition:** a container passes contract, parity, unknown-category, malformed-input and representative load tests before registration.

## 10. Step 8 — Separate CI, training, release and deployment

**Historical proposed matrix:** the current four-workflow implementation is
documented in the [CI/CD overview](../cicd/2_CICD_SUMMARY.md#workflow-triggers-resources-and-permissions).
In particular there is no VM fitting stage or manual Deployment trigger,
and Monitoring/CT are not additional Actions workflows.

| Workflow | Trigger | Main work | Result |
| --- | --- | --- | --- |
| CI | PR and relevant pushes | Lock/lint checks, unit/contract tests, sample pipeline, container build check | Verified change, no production side effects |
| Training/delivery | Trusted main changes affecting data/features/model, manual dispatch, approved data update | Full validation/training, MLflow logging, candidate comparison | Registered candidate and evaluation evidence |
| Release | Candidate satisfies versioned gates | Package exact pipeline/artifacts, scan/test, push immutable GHCR image | Release manifest and staging candidate |
| Deployment | Successful staged release | Pull digest, start replacement, verify, route traffic, rollback if needed | Recorded production release |
| Monitoring | Scheduled on VM3 (VM2 in fallback) or trusted scheduled workflow; label release | Data quality, drift, label matching, performance/alerts | Persisted report and dashboard updates |
| CT bonus | Approved monitoring trigger plus sufficient new labels | Retrain, evaluate and enter existing release gates | Candidate, never automatic unchecked replacement |

Use maintained releases of `actions/checkout`, `actions/setup-python`, `actions/cache`, `actions/upload-artifact`, `actions/download-artifact`, `docker/setup-buildx-action`, `docker/login-action` and `docker/build-push-action` as applicable. Choose verified releases at implementation time and pin third-party actions to commit SHAs. The installed classroom workflow's action versions should not be copied unquestioningly.

Cache dependency downloads and content-addressed prepared data, not mutable production models masquerading as a cache. Avoid full training on every documentation change. Give workflow tokens least necessary permissions; allow package publication only in trusted release jobs. Scope secrets by environment. Configure concurrency so two deployments cannot race, and training runs cannot exhaust the VM.

Versioned promotion gates should cover baseline/champion comparison on the same eligible validation window, per-class/subgroup regressions with sufficient support, artifact integrity, API parity, latency/memory and data quality. Initial numerical gates are engineering targets to calibrate, not assignment thresholds. Do not repeatedly use the protected final holdout as a release-tuning leaderboard.

For the first release, prefer packaging the small model and preprocessing assets in the immutable inference image: it provides an atomic tested unit and easy rollback. If model size makes this inefficient, download a pinned artifact at deployment, verify checksum and mount read-only. Never download an unversioned artifact at request time. Training needs its own container; serving must not train on startup.

On VM2, use blue/green containers behind a proxy if memory permits. Start the candidate on a separate internal port, test readiness/contract/load, switch the proxy, and keep the old release briefly available. Revert on operational failures. True predictive rollback requires later labeled evidence; immediate smoke tests cannot measure future accuracy. If resources cannot support two copies, document a simpler controlled restart and its downtime tradeoff.

Staging runs on VM1 in both layouts and must pass before this production rollout. Promote its exact tested release manifest and image/model digests. Observe deployment from VM3 in the recommended layout; in the fallback, use VM2's monitoring plus VM1's independent availability probe. Follow the infrastructure setup and recovery procedures in Section 2.

**Completion condition:** a trusted change can produce a trained, registered, tested and deployed release with no undocumented manual artifact copying, and the previous release can be restored.

## 11. Step 9 — Build monitoring for delayed labels and subgroups

### Persist the prediction evidence first

Store one event per input record: request ID, row index, evaluator/flight key where available, raw-input hash, prediction timestamp, scheduled flight date/time, operating airline, origin airport, model/release version, predicted class, internal class probabilities and quality flags. Preserve the original pre-label event. Use persistent storage, explicit retention and backups; stdout alone is insufficient.

In the three-VM layout, VM2 buffers these events locally and forwards them to VM3's durable ingestion/storage service. In the two-VM fallback, that service is a separate project on VM2. Both use acknowledged delivery, retries and event-ID deduplication; neither makes ordinary inference depend on monitoring being continuously reachable. Monitor buffer capacity and apply the explicit storage-exhaustion policy from Section 2.

Prefer a provided stable record ID for matching labels. If unavailable, validate a composite key using date, operating airline, flight number, origin, destination and scheduled departure time where supplied. Keys may collide or differ after normalization: reconcile ambiguities and report unmatched/duplicate rates instead of joining by row order. Confirm the evaluator returns sufficient matching attributes early.

Label ingestion is idempotent, records label-release time and corrections, and joins labels to the exact prediction/model that existed before release. Never regenerate historical predictions with the newest model and call that deployed performance. Replays of a candidate on released data must be explicitly labeled retrospective evaluations.

### Three monitoring layers

| Layer | Without labels? | Measures | Response |
| --- | --- | --- | --- |
| Service | Yes | Availability, errors, batch size, latency, CPU/RAM/disk, loaded release | Restore service, diagnose or roll back |
| Input/behavior | Yes | Missing/invalid fields, unknown categories, numerical/categorical drift, prediction mix | Investigate schema/population change |
| Predictive performance | No | Overall/per-class/subgroup scores, confusion matrices, label coverage | Diagnose degradation, consider retraining |

Prediction confidence and class-distribution changes are signals, not proof of accuracy degradation. No-label monitoring cannot establish true concept/performance drift. Evidently documents this distinction and drift testing options: [data drift](https://docs.evidentlyai.com/metrics/explainer_drift).

Numerical measures can include Wasserstein distance and KS effect statistics; categorical measures can include Jensen–Shannon divergence or total variation, plus unknown-category rates. PSI is an optional binned descriptive metric, with training-fixed bins and explicit smoothing. Large sample sizes make p-values sensitive to negligible changes: alert using effect size, minimum sample size and persistence. Do not treat a common PSI threshold as universal truth.

Compare against both the release's training reference and a suitable seasonal or recent stable reference. Do not let a rolling baseline silently absorb sustained deterioration. Input drift may be harmless seasonality; investigate whether labels later confirm a problem. Record reference versions and monitor settings with reports.

### Subgroup performance and population composition

Compute metrics per operating airline and origin airport, with class support, labeled coverage, confusion counts and uncertainty. Monitor newly introduced groups separately. Add airline×origin intersections for sufficiently populated or operationally important combinations, while limiting the testing burden.

Compare each group with its own baseline, not only with the global average. Display both traffic-weighted overall results and group-level results; changing traffic mix can hide degradation. A fixed-composition comparison across shared groups can help separate composition change from deterioration within a group, with limitations documented for new or disappearing groups.

For small windows, aggregate over longer periods or show a low-support status rather than a noisy red alarm. A group may have many flights but very few severe cases, so support checks should consider the relevant class. Address multiple testing with false-discovery control or a small preregistered alert set, persistence and practical effect thresholds.

### Alert policy

Define severity, owner, evidence, deduplication key, cooldown and action for every alert. Example initial policies to backtest:

- Service critical: sustained readiness failure, an elevated error ratio after minimum traffic, or imminent disk exhaustion.
- Data warning: unknown-category/missingness increase persists across windows and exceeds a practical effect threshold.
- Model warning: a sufficiently supported airline/airport loses, for example, more than 0.05 absolute macro-F1 or 0.10 severe recall relative to its reference, confirmed across windows or with convincing uncertainty evidence.
- Model critical: broad, sustained labeled deterioration requiring rollback/retraining investigation.

Those numbers are starting hypotheses, not universal cutoffs. Tune alerts against historical windows to limit false alarms. Distinguish low label coverage from model deterioration. Compute by flight/event period and cohort maturity, not merely label ingestion time; late labels can otherwise create misleading trends.

Use bounded Prometheus label dimensions. Request IDs, raw flight numbers, full dates and airline×route cross-products belong in event storage/reports, not time-series labels. Keep a bounded airline/airport set plus aggregate buckets and inspect detailed reports separately. This follows [Prometheus naming/cardinality guidance](https://prometheus.io/docs/practices/naming/).

Provision Grafana dashboards and alert rules from versioned configuration. An alert visible in the UI is the first demonstration; add team-authorized notification destinations during implementation.

**Completion condition:** the system can show that an airline or airport degraded while the overall score stayed stable, and trace the finding to the original predictions and released labels.

## 12. Step 10 — Demonstrate controlled failures and optional retraining

Required demonstrations should include unseen airline/airport values, missing optional data, malformed mandatory fields, invalid scheduled times, large valid batches, altered input distribution and a subgroup-specific degradation scenario. Simulated scenarios must be clearly labeled; never pass fabricated labels off as real round outcomes.

Use a real historical later window for a realistic replay, and separately construct a controlled subgroup scenario to prove the alert path. Persist the report, alert and operational response. A drift library screenshot alone does not demonstrate an effective monitoring system.

For CT, input drift initially opens an investigation. Train only when sufficient valid labels/data are available and instructor rules allow their use. Apply cooldowns, data-volume floors and deduplicated triggers to avoid a retraining loop. Compare expanding-history and recent-window training if old patterns become stale. Evaluate candidates on a later labeled interval excluded from their training and against the champion on the same records. Keep explicit allowances for different period difficulty.

CT follows the same registry, release and rollback gates. It must not mean “drift detected, overwrite production model.” Keep an auditable trigger-to-run-to-release chain. You can automate training while retaining cautious promotion when the evidence is weak.

DVC is attractive as a relatively contained bonus: immutable source files and prepared partitions can live on VM1, while Git tracks pointers and pipeline definitions. Define stages for normalization, validation, features, training and evaluation; record dependencies and parameters so changes invalidate appropriate stages. Keep MLflow as the experiment/model authority rather than duplicating competing registries. Demonstrate a clean-checkout reproduction using the data remote. See [DVC pipelines](https://doc.dvc.org/user-guide/pipelines).

## 13. Verification strategy and lessons from the nearby exercises

Tests should protect requirements and observed failure modes, not merely mirror implementation.

| Test family | Essential cases |
| --- | --- |
| Target/eligibility | Negative arrival delays, 14/15/59/60-minute boundaries, missing labels, cancelled/diverted exclusions |
| Leakage | Outcome fields excluded; learned preprocessing never fitted on validation; historical tables respect label availability |
| Time parsing | Leading zeros, integer/string forms, midnight convention, invalid minutes and overnight/time-zone assumptions |
| Categories | Unknown airline/origin/destination, missing optional category, stable fitted mappings |
| Parity | Same raw records produce identical offline/API predictions; serialization preserves behavior |
| Batch contract | Counts/order, duplicate records, single versus batch equivalence, permutation invariance, empty policy |
| Malformed requests | Wrong envelope, missing mandatory fields, invalid types/dates, NaN/infinity policy, oversized payload |
| Integration | Clean-sample pipeline → logged artifact → container load → request → prediction event → label join → report |
| Monitoring | Idempotent label ingestion, ambiguous/unmatched IDs, low-support handling, subgroup alert despite stable global score |
| Deployment | Candidate readiness failure, pinned artifacts, successful rollback and release identity |

Use small synthetic fixtures in fast CI, a pinned representative BTS sample for integration, and full data/load checks in trusted delivery. A model-quality gate is separate from deterministic unit tests. Record performance measurements at realistic batch sizes and concurrency once limits are known.

The nearby notebook illustrates pitfalls to avoid: scaling is fitted before the train/test split; some feature-selection analyses use the full labeled dataset; failure-mode flags remain candidates in a feature matrix predicting machine failure; and the Flask serving scaffold constructs a feature representation different from some notebook training paths. These findings concern the maintenance exercise, not the flight dataset, but directly motivate fold-contained pipelines and parity tests. The example workflow demonstrates build/push mechanics rather than full production deployment and monitoring. Its minimal Iris tests cannot substitute for this project's contract and leakage checks.

## 14. Delivery schedule and completion gates

| Dates, 2026 | Work | Completion evidence |
| --- | --- | --- |
| 12–18 October | Resolve contract questions, request three VMs with two-VM fallback, create repository/decisions, acquire initial monthly data | Requirements checklist, manifest, schema, topology and runner/network plan |
| 19–25 October | Complete ingestion/quality checks, freeze temporal splits, build dummy/logistic baseline and MLflow logging | Reproducible sample/full training path and baseline report |
| 26 October–1 November | Shared predictor package, `/classify`, training/serving containers, fast CI and registry | Passing parity/robustness tests and immutable candidate |
| 2–8 November | Full training/delivery/deployment automation, staging promotion, network verification, registration, rollback and event-buffer rehearsal | Live endpoint, staged release lineage, recovery and selected-topology acceptance evidence |
| 9 November | Checkpoint rehearsal and buffer | Every member can explain and demonstrate the full baseline path |
| 10 November | Checkpoint | Required baseline, versioning, automation, containerized training/serving and registered endpoint |
| 11–22 November | Prediction/label persistence, drift and subgroup performance, Grafana/alerts | Delayed-label and subgroup-degradation demonstration |
| 23–29 November | Bounded challenger/feature experiments, DVC if capacity permits, conditional CT | Justified champion and reproducibility evidence |
| 30 November–6 December | Failure drills, load/rollback/restore tests, technical report and assessments | Complete acceptance checklist and evidence archive |
| 7–10 December | Release freeze, final rehearsal, resolve remaining defects | Clean-checkout reproduction and individual defenses ready |
| 11 December | Final submission | Full system, report, contribution and assessment records |

Bring prediction logging into the checkpoint release if possible: later monitoring cannot recover original predictions that were never stored. Prioritize infrastructure access over tuning because VM/network delays can block the checkpoint.

For four members, use primary ownership of data/features, models/tracking, API/deployment, and CI/monitoring/documentation, with review across boundaries. Rotate demonstrations so every member understands ingestion, validation, model selection, deployment and monitoring. Maintain issue/PR evidence and short decision reviews throughout; individual defense requires understanding teammates' work.

## 15. Definition of done and recommended first iteration

The system is complete when a clean checkout and authorized data snapshot can reproduce a tracked model; a trusted automated workflow can deploy a pinned release; `/classify` follows the raw BTS batch contract under realistic inputs; predictions survive restart and match later labels; overall and subgroup monitoring produces actionable evidence; and a failed release can be rolled back. The report must justify decisions using measurements and limitations, not authority from an AI recommendation.

Initial priority order:

1. Contract/data availability audit and VM access.
2. Immutable ingestion plus temporal split specification.
3. Dummy and logistic baselines with complete MLflow lineage.
4. Shared predictor and robust API.
5. Automated containerized training, registry, deployment and registration.
6. Persistent prediction records and delayed-label/subgroup monitoring.
7. LightGBM and feature ablations.
8. DVC and gated CT if the mandatory system is stable.

The first implementation iteration should deliver the data dictionary, leakage allowlist, download manifest, quality checks and temporal split specification. That establishes the evidence needed to choose models intelligently and prevents investing in an invalid prediction setup.
