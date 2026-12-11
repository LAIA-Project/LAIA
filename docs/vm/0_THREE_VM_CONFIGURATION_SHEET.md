# LAIA — three-VM infrastructure and MLOps configuration sheet

> See the [system and experiment map](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md#ci-and-vm-topology) for the latest documented placement and commissioning status alongside this historical inventory.

Prepared 15 October 2026; resource allocation and staging parity revised 16 October 2026. Profile: `three_vm`. Audience: project team and departmental IT.

This is an implementation runbook, not evidence of a deployed system. It follows the project’s existing architecture; no VMs, GitHub settings, accounts or workflows were changed while preparing it. Complete the blank inventory before executing host-specific commands. VM resources and addresses come from 1_VM-configs.md, the ground truth inventory. Port choices and directory names remain proposed conventions until approved. For the command-level procedure, follow Section 9 in order; Sections 1–8 explain the architecture, policies and acceptance criteria.

## 1. Project baseline and architecture

Project sources: [engineering plan](../planning/0_IMPLEMENTATION_PLAN.md), [CI/CD plan](../cicd/0_implementation_plan_cicd.md), [data plan](../feature-engineering/0_DATASET_PLAN.md), and [tutorial review](../planning/1_TUTORIAL_REPOSITORY_ANALYSIS.md). These documents remain authoritative for modeling and assignment interpretation. Their requirements are distinguished below from configuration recommendations.

The application predicts flight-delay severity from raw BTS records using only information available before scheduled departure. Initial development uses eligible 2022–2023 records. Exclude cancelled/diverted flights and invalid labels. The target is `on_time` below 15 minutes, `moderate_delay` from 15 to below 60, and `severe_delay` at 60 or above. POST `/classify` accepts `instances` and returns `classifications` in the same order. Exact evaluator fields, access route, batch limits and authentication still need confirmation.

```mermaid
flowchart TD
  DEV[Developers: individual GitHub accounts] --> GH[GitHub repository and Actions]
  DEV --> VPN[Department VPN: individual accounts]
  VPN --> ADMIN[Private administrative access to VMs]
  GH --> CI[GitHub-hosted CI and training-image build]
  CI --> REG[GHCR: immutable container digests]
  V1[VM1: trusted training and staging runners] -->|Outbound HTTPS: receive jobs| GH
  V2[VM2: trusted production runner] -->|Outbound HTTPS: receive jobs| GH
  REG -->|Pull pinned images| V1
  REG -->|Pull exact staged image| V2
  V1 --> TRACK[VM1: MLflow, PostgreSQL, artifacts and BTS data]
  V1 --> STAGE[VM1: actual staging API]
  V2 --> PROD[VM2: proxy, production API and durable event spool]
  PROD -->|Authenticated events: retry and acknowledgement| MON[VM3: ingestion, event and label database]
  M3[VM3: Prometheus, Grafana, Alertmanager and reports] -->|Private scrape and probes| STAGE
  M3 -->|Private scrape and probes| PROD
  MON --> M3
  EVAL[Central evaluator: approved departmental route] --> PROD
```

Runner arrows indicate connections initiated inside the department. No inbound GitHub webhook or personal VPN session is required. Administrative VPN access and evaluator access are separate routes. Outbound access must cover Actions artifacts, updates and GHCR dependencies, not only `github.com` [S1].

| Host | Services and state | Proposed runner routing | Selected allocation |
| --- | --- | --- | --- |
| VM1 / `laia-dev` | MLflow; metadata PostgreSQL; artifacts; versioned data; containerized training; isolated staging Compose project | `flight-training`, `flight-staging` | **6 vCPUs; 8 GiB RAM; 50 GB total disk; 10.17.0.202** |
| VM2 / `laia-prod` | Production proxy and inference; durable event spool; release records; previous release | `flight-production` | **2 vCPUs; 4 GiB RAM; 25 GB total disk; 10.17.0.230** |
| VM3 / `laia-monitor` | Authenticated ingestion; separate prediction/label PostgreSQL; Prometheus/Grafana/Alertmanager; report jobs | No Actions runner initially; local systemd timers | **2 vCPUs; 4 GiB RAM; 25 GB total disk; 10.17.0.166** |

Selected OS: **Ubuntu Server 22.04 on all three hosts**. Ground truth: [1_VM-configs.md](1_VM-configs.md). Combined allocation: **10 vCPUs, 16 GiB RAM and 100 GB total disk**. VM1 has 50 GB total; VM2 and VM3 have 25 GB each. The inventory does not establish whether VM1 uses one expanded disk or two disks; inspect the real layout before mounting or growing anything. Earlier discussion of an optional extra 25 GB is superseded by this inventory.

Recorded disk names: VM1 **`laia-dev`**, VM2 **`laia-prod`**, VM3 **`laia-monitoring`**. These identify disks in the VM inventory; they do not establish Linux device paths, filesystem labels or UUIDs. VM3's recorded VM name/hostname remains `laia-monitor`, distinct from its disk name `laia-monitoring`. Verify the guest device mapping with `lsblk -f` and the portal before performing storage operations; use the verified filesystem UUID for persistent mounts.

Process data in monthly batches, keep compact selected-column Parquet, bound Docker cache/logs and retain backups outside the source VM. Do not automatically delete current/previous release images or persistent state. Measure usable space before downloading all data; 50 GB still includes the OS, images and experiment artifacts.

Docker Compose is sufficient initially. All hosts are single points of failure for their role; three VMs do not provide inference failover.

### Staging and production parity

VM1 has more total resources because it also hosts training and tracking. Its staging application must nevertheless match production in the following ways:

| Match between staging and production | Configuration rule |
| --- | --- |
| Application and fitted predictor | Promote the exact same serving image digest, including preprocessing/model assets; do not rebuild after staging |
| Runtime behavior | Same dependencies, worker count, model thread settings, health checks and proxy behavior |
| Resource envelope | Same inference container CPU/RAM limits and corresponding proxy limits; verify limits are actually enforced |
| Deployment procedure | Same versioned rollout tooling, readiness/contract checks and compatible configuration schema |
| Deliberate environment differences | Separate URLs, credentials, event namespaces, state volumes and external service destinations; record these differences explicitly |

VM2 has **4 GiB for the entire host**, not a 4 GiB application allowance. Measure OS, Docker, proxy, runner and spool/forwarder overhead; choose inference limits that leave headroom, including a second predictor during blue/green rollout if used. Apply the resulting tested application limits unchanged to staging. Application limits remain TBD until measured; do not allocate all 8 GiB of VM1 to staging.

Start one training job at a time on VM1, capped at **4 CPUs and approximately 4 GiB RAM**, with matching model thread limits. These are initial caps, not guaranteed available capacity: lower them if tracking/OS/staging memory needs require it. Pause training during staging validation, particularly load tests, and reserve capacity for tracking and staging through the shared workload lock. Container limits constrain consumption but do not alone guarantee reserved capacity.

Shared-host contention means staging performance is not proof of VM2 capacity. Use staging for functional, parity and rollout validation, then perform bounded smoke/performance checks through the actual production route after rollout, with rollback available. Benchmark blue/green headroom before enabling overlapping containers; use a documented controlled restart if the 4 GiB host cannot safely fit both.

Unlike a central SSH deployment design, this project uses local runners on VM1 and VM2. Routine deployment therefore needs neither cross-host deployment SSH keys nor a shared VPN account. Bootstrap and administration still use individual SSH identities. VM3 configuration can initially be installed through an administrator’s reviewed, versioned setup procedure.

## 2. Inventory to complete before provisioning

| Setting | Value to record | Owner |
| --- | --- | --- |
| GitHub repository and owner | [BrunoSuDu/LAIA](https://github.com/BrunoSuDu/LAIA); personal owner BrunoSuDu | Repository administrator |
| Repository visibility and GitHub plan | **TBD**; verify environments, branch rules and runner restrictions available | Repository administrator |
| VM1 / VM2 / VM3 private IP and DNS | 10.17.0.202 / 10.17.0.230 / 10.17.0.166; DNS TBD | IT |
| Linux distribution, release, architecture | Ubuntu Server 22.04 selected; verify release and CPU architecture on each host |  IT |
| CPU, RAM and persistent disk per host | Ground truth: VM1 6/8 GiB/50 GB; VM2 2/4 GiB/25 GB; VM3 2/4 GiB/25 GB; verify OS-visible capacity |  IT/team |
| VPN, SSH bastion and admin users | SSH accounts already configured on all three VMs (confirmed by team); retain institutional VPN/bastion details | IT/team |
| Tracking / staging / production / monitoring URLs | **TBD**; use approved DNS and certificates | IT/team |
| Evaluator network source and route | **TBD**; test from evaluator’s network | IT/instructor |
| Backup destination and access | **TBD**, outside the source VM | IT/team |
| Service owners, recovery contacts and patch window | **TBD** | Team |
| API batch/concurrency/latency requirements | **TBD with instructor** | Application owner |
| Retention, spool capacity and disk alert limits | **TBD after measurements** | Operations owner |
| Recovery objectives | Proposed daily backup / ≤24-hour backup data loss / same-working-day restore; confirm stricter event requirements | Team/IT |

Do not put passwords, private keys or tokens in this inventory. Record their storage location and responsible owner instead.

## 3. Network and identity configuration

### Network allowlist

Default to denying unspecified inbound connections. Use the department’s approved firewall controls and verify effective access from another host. Ports below are examples to finalize with IT.

| Source → destination | Proposed destination | Purpose / restriction |
| --- | --- | --- |
| Administrators over VPN/bastion → each VM | TCP 22 | Individual SSH keys; restrict to approved admin sources |
| VM1 and VM2 → GitHub, Actions and GHCR dependencies | TCP 443 outbound | Runner jobs, updates, artifacts and registry; use current domain list [S1] |
| All VMs → approved package registries, DNS, time and backup services | IT-approved ports | Bootstrap, updates, time sync, backups; allow only required destinations |
| Developers over VPN → VM1 | HTTPS 443 proxy | Authenticated tracking and staging; distinct hostnames/routes |
| Evaluator → VM2 | HTTPS 443 proxy, or approved evaluator port | Only required inference routes; route must work without a developer VPN session |
| VM2 → VM3 | HTTPS 443 ingestion route | Dedicated scoped ingestion identity; no database access |
| VM3 → VM1 and VM2 | Approved metrics ports; HTTPS 443 probes | Scrape/probe only; e.g. host exporter 9100 and protected application metrics |
| Administrators over VPN → VM3 | HTTPS 443 proxy | Authenticated monitoring UI |
| Application containers → their local PostgreSQL | Container network TCP 5432 | Do not publish PostgreSQL on host interfaces |
| VM1/VM2/VM3 → off-host backup destination | IT-approved route | Dedicated backup access and restore permissions |

MLflow 5000, staging API 8001, inference backend 8000, Grafana 3000, Prometheus 9090 and Alertmanager 9093 may remain container-internal behind proxies. A proxy container reaches a backend through their shared Compose network; host loopback is not the proxy container’s loopback. Compose service names do not resolve across VMs. Use private DNS for cross-host traffic.

Docker publishes ports on all interfaces unless explicitly bound. Its network rules can bypass expected UFW behavior; inspect and test actual exposure rather than relying on UFW status [S5]. Never publish the Docker API/socket as a remote administration endpoint.

### Credential ownership

| Credential | Created/held by | Use and storage |
| --- | --- | --- |
| Personal GitHub and VPN identities | Each member / IT | Interactive access only; never copied to runners |
| Runner registration token | Authorized repository/organization administrator | Short-lived bootstrap token from GitHub runner setup; do not commit, log or retain in scripts |
| Runner’s persistent registration credentials | Runner service | Protected runner directory; revoke runner registration if compromised |
| Workflow `GITHUB_TOKEN` | GitHub, per job | Checkout, artifacts, GHCR; least permissions per job; no manually created personal token required [S3] |
| MLflow service and PostgreSQL credentials | Infrastructure owner | Host-owned secret files / approved secret store; training gets tracking access, not DB superuser |
| Event ingestion credential | Monitoring owner | VM2 producer and VM3 verifier; scoped to event submission; rotatable independently |
| UI credentials and TLS private keys | IT/service owner | Protected host paths/secret store; no image layers or Git |
| Backup identity | IT/backup owner | Separate from production deployment; protected host storage |

Use host secret files with restrictive permissions and mount only into the consuming service. Compose secrets are a delivery mechanism; ordinary local files are not automatically encrypted. Never echo secrets, enable shell tracing around them or store them in build arguments. Review workflow logs for exposure and rotate leaked credentials immediately.

## 4. Step-by-step infrastructure setup

### Step 1 — Confirm departmental prerequisites

**Owner:** IT with team. Complete the inventory and routes above. Confirm persistent disks survive reboots and VM policy permits Actions runners and Docker workloads. Resolve evaluator-to-VM2 connectivity independently of GitHub connectivity.

**Acceptance:** a team member can administer each VM through their own VPN/SSH identity; each host resolves approved destinations; VM1/VM2 reach the required Actions/GHCR endpoints; evaluator access has an agreed test plan.

### Step 2 — Prepare all three Linux hosts

**Owner:** infrastructure administrator.

1. Apply approved OS updates; configure hostnames and time synchronization; use the existing administrator accounts.
2. Install Docker Engine and the Compose plugin using instructions for the actual distribution [S6]. Install Git where workflow checkout needs it, CA certificates and basic diagnostic tools.
3. Enable Docker startup and confirm `docker version` and `docker compose version`. Record versions and CPU architecture.
4. Create persistent directories under `/srv/laia` and configuration under `/etc/laia`. Assign ownership per service; never make the entire tree world-writable.
5. Configure firewall rules, TLS trust and DNS. Use institutional certificates/CA where available; avoid disabling certificate validation.
6. Set log rotation, disk alerts, patch ownership and backup scheduling. Measure available RAM/CPU before choosing container limits.

Suggested state layout:

```text
VM1 /srv/laia/{data,mlflow-artifacts,postgres,staging,releases}
VM2 /srv/laia/{production,prediction-spool,releases}
VM3 /srv/laia/{events-db,prometheus,grafana,reports,releases}
Each /etc/laia/{config,secrets}       # protected, outside repository
Each /opt/laia                      # reviewed deployment/configuration tooling
```

Use named volumes instead of directories if preferred, but document their names and restore procedure. Do not copy live PostgreSQL data directories as the sole backup method.

**Acceptance:** Docker/Compose work, state survives a controlled reboot, host time agrees, required routes work, and unpublished database/backend ports cannot be reached remotely.

### Step 3 — Secure GitHub before attaching internal runners

**Owner:** repository administrator.

1. Use the team repository with individual collaborators; prefer an organization if departmental policy permits.
2. Require reviewed changes to `main`, passing hosted CI and review of `.github/workflows/`, `infra/`, deployment tools and dependency locks. Use CODEOWNERS and enforcement where supported.
3. Set default workflow token permissions to read-only; grant write access only in publishing/registry jobs.
4. Create `training`, `staging` and `production` environments where available. Restrict deployment branches to the trusted release branch. Optional production human approval is a team policy choice; fully automatic deployment can rely on enforced reviews plus automated gates.
5. Check GitHub plan/visibility support for environments and protection features [S4]. If required controls are unavailable, choose a supported plan or an equivalent independently enforced deployment admission mechanism before enabling the runner.
6. Permit only reviewed Actions, pin third-party Actions to reviewed full commit SHAs, and maintain an update procedure.
7. Route PRs, forks and Dependabot validation to hosted runners. Never use `pull_request_target` to execute untrusted contribution code with internal access. Validate `workflow_run` provenance before privileged follow-on jobs [S2].

**Acceptance:** an untrusted PR cannot schedule an internal job or publish a release, and cannot obtain production secrets. Document who can change runner routing and branch rules.

### Step 4 — Install and constrain internal runners

**Owner:** infrastructure and repository administrators together.

1. Create dedicated non-root service identities: VM1 training and staging identities; VM2 production identity. Keep runner working directories separate.
2. In GitHub’s self-hosted runner setup, select the actual host OS/architecture. Use the current download and checksum instructions shown by GitHub rather than a hard-coded runner release.
3. Register with labels `flight-training`, `flight-staging` or `flight-production` as appropriate; install each runner as a systemd service using its supplied service installer. Keep runner updates enabled and monitor service health.
4. Restrict repository access through runner groups where supported. Labels route jobs; labels alone are not an authorization boundary.
5. Give only the required deployment capability. Membership in the Docker group, access to the Docker socket, or general Docker sudo access is effectively host-root capability. Do not describe a Docker-capable runner as least-privileged merely because its Linux account is non-root.
6. Prefer rootless Docker where compatible, or an administrator-owned narrow deployment helper that validates allowed digest, image namespace, Compose file and target. The helper must not accept arbitrary Compose files, mounts or commands from jobs. Record residual host privilege if conventional Docker access is accepted for this project.
7. Do not place production credentials on VM1. Separate VM1 runner accounts/labels reduce accidental sharing but do not isolate a host from a Docker-capable training job. Only trusted code runs there; use resource scheduling and document this shared-host risk.
8. Add always-run cleanup of temporary job containers and job-scoped credentials. Do not prune running releases, retained rollback images, state volumes or the event spool.

**Acceptance:** runners appear online and execute a trusted diagnostic workflow. A job on one role cannot select another role by a broad `self-hosted` label. Check actual runner/group policy as well as YAML. No personal SSH or VPN credential is present.

### Step 5 — Configure VM1 tracking, training and staging

**Owner:** ML/infrastructure owner.

1. Create a tracking Compose project: PostgreSQL with its own database/user and persistent storage; MLflow tracking/registry; persistent artifacts served through MLflow; authenticated private proxy. Keep database credentials out of client jobs.
2. Pin compatible service images and configure the chosen MLflow version’s authentication/proxy/allowed-host behavior explicitly. Do not expose an unauthenticated tracking server outside its intended boundary.
3. Test experiment creation, parameter/metric logging, artifact upload/download, model registration and restoration of metadata plus artifacts.
4. Store raw/prepared BTS snapshots and manifests in persistent data storage; checksum inputs. Mount training inputs read-only where possible. Do not put full flight data in Git or CI artifacts.
5. Run training inside the pinned training image, with explicit CPU/RAM/thread budgets, fixed seed, temporal splits and locked dependencies. Start with one training job at a time, initially capped at 4 CPUs and approximately 4 GiB RAM, subject to the shared-host headroom rules in Section 1.
6. Create a separate staging Compose project, configuration, proxy route and event namespace. Apply the same tested application resource limits, workers, threads and proxy behavior as production (Section 1). Reserve resources for tracking/staging and pause training during staging validation. Use a shared VM1 workload lock or scheduling policy across training and staging runners.
7. Package the entire fitted predictor—preprocessing, lookups, class mapping and model—into the final serving image. Production startup must not resolve a moving MLflow alias or require VM1 to be available.

**Acceptance:** a bounded BTS fixture produces a traceable registered candidate; the candidate runs on the actual staging URL; tracking/data state survives restart; staging events cannot contaminate production reports.

### Step 6 — Configure VM2 production foundations

**Owner:** application/deployment owner.

1. Create production proxy and inference Compose configuration, independent of any training environment. Run application containers as non-root where compatible; omit unnecessary host mounts/capabilities.
2. Reference images as `ghcr.io/brunosudu/laia-serving@sha256:DIGEST`. Never select runtime code/model through `latest`, `production` or another mutable pointer.
3. Configure liveness separately from readiness. Proposed endpoints `/health/live` and `/health/ready` must be implemented; readiness succeeds only after loading and verifying the complete predictor.
4. Persist prediction events in a local spool before treating them as durably recorded. Forward asynchronously to VM3; retry with backoff; delete/mark sent only after durable acknowledgement. Agree behavior when spool capacity is exhausted—such as explicit failed requests—rather than silently discarding evidence.
5. Set bounded worker counts, model threads, payload handling and memory/CPU limits after representative tests. Configure restart policy, log rotation and a recorded boot recovery procedure.
6. Install an administrator-reviewed rollout tool. It validates the release manifest, starts the candidate, performs checks, switches the proxy and records actual state. Serialize all rollout/rollback operations with a host lock as well as Actions concurrency.
7. Prefer blue/green deployment if memory supports both versions; otherwise document controlled restart downtime. Retain the previous image, manifest and required configuration locally for rollback.

**Acceptance:** `/classify` works through the evaluator-facing route; reboot restores the last deployed release; VM1 being unavailable does not prevent an already cached release from starting; a failed candidate leaves or restores the previous release.

### Step 7 — Configure VM3 monitoring and delayed-label storage

**Owner:** monitoring owner.

1. Create a monitoring Compose project containing authenticated event ingestion, a dedicated prediction/label PostgreSQL database, Prometheus, Grafana, Alertmanager and report tooling. Do not reuse the MLflow database or its credentials.
2. Make event ingestion idempotent using stable event IDs. Acknowledge only after durable storage. Preserve original predictions and release identity when labels arrive.
3. Scrape VM1/VM2 health, resource use, API latency/errors, readiness and spool backlog. Probe the actual production proxy route independently from VM2.
4. Configure dashboards for service health, disk/backlog, input quality/drift and delayed-label model performance. Keep class/airline/origin metrics bounded; do not use request IDs or flight IDs as Prometheus labels.
5. Run report/label ingestion jobs with local systemd timers initially, using pinned containers, scoped local credentials, locks and persisted outputs. No third Actions runner is required.
6. Match released labels using provided stable IDs, or a validated composite flight key. Report duplicate, ambiguous and unmatched keys and labeled coverage. Never join by row position.
7. Compute macro-F1, class recall and airline/origin metrics with class support and uncertainty. Compute ROC/PR only when probabilities and valid class support exist. Record reference versions, seasonal context and minimum-support/persistence policies for drift alerts.
8. Configure an approved alert destination and test it during setup. Alert destination credentials remain local secrets. Drift may initiate investigation; it does not directly authorize production replacement.

**Acceptance:** an outage of VM2 is detected from VM3; an outage of VM3 leaves VM2 serving while spool space remains; replay after recovery gives no duplicate logical events; a sample label batch yields traceable overall/subgroup reports.

### Step 8 — Configure backups and recovery

**Owner:** operations owner with IT.

1. Back up MLflow PostgreSQL consistently, artifacts and data manifests; retain the data snapshot or its reproducible off-host source.
2. Back up monitoring PostgreSQL, dashboards/rules/reports and configuration. Protect secret backups separately with restricted access.
3. Retain release manifests, staged image digests, deployment records, previous release/config and prediction-spool recovery procedure. Cache current/previous images so a registry interruption does not defeat ordinary restart/rollback.
4. Copy backups outside the originating VM. A VM-local backup cannot recover a lost VM. Record schedule, retention, encryption/access and failure alerts.
5. Restore into an isolated location. Verify experiments/artifacts, original prediction records and label joins—not merely file existence. Record observed recovery time and recoverable interval.

**Acceptance:** a documented restore drill succeeds and demonstrates the agreed recovery objectives.

## 5. Pipeline configuration, stage by stage

Preserve the professor’s four conceptual stages and the existing four-workflow plan. Files below are proposed implementation targets, not files already present.

| Stage / proposed workflow | Trigger and execution | Required actions | Output / next-stage condition |
| --- | --- | --- | --- |
| 1. CI — `1_continuous_integration.yml` | PR and trusted main push; GitHub-hosted | Frozen install; lint/unit/data/API tests on small fixture; container checks; only trusted main publishes training image | Exact tested source SHA, training image digest and CI evidence |
| 2. Delivery — `2_continuous_delivery.yml` | Successful trusted main CI; VM1 `flight-training` | Validate provenance; checkout original SHA; train/evaluate temporal candidates; log MLflow; enforce quality policy; register candidate; build/publish complete serving image | Unique release manifest, model version, serving digest, reports; no premature production alias |
| 3. Staging — `3_continuous_staging.yml` | Successful admitted delivery; VM1 `flight-staging` | Validate exact predecessor manifest; deploy pinned serving digest on real staging; readiness/contract/parity/resource/event checks | Immutable staging evidence tied to the exact release |
| 4. Deployment — `4_continuous_deployment.yml` | Successful admitted staging; VM2 `flight-production` | Verify release/evidence; pull exact image; rollout; check actual proxy route; rollback if operational checks fail; persist state | Deployment evidence; production alias updated only after healthy rollout |

GitHub-hosted CI cannot assume access to private MLflow or BTS storage. Keep ordinary unit tests independent of those services. VM1 publishes the model-specific serving image after training; it cannot already exist in its final form before the predictor is selected.

### Step 9 — Define the immutable release contract first

Each release needs a unique ID including run identity, not only a commit SHA: the same code may be trained on different data/configurations. Persist these fields:

| Group | Required content |
| --- | --- |
| Source and origin | Repository, original tested source SHA, trusted event/branch, originating run ID/attempt |
| Data and procedure | Source/prepared manifest hashes, split cutoffs, legal-feature/schema/config hashes, seed, dependency/runtime identity |
| Training and predictor | Training image digest, MLflow run and exact model version, predictor checksums, class mapping/preprocessing identity |
| Serving | Final serving image digest, CPU platform, API schema version |
| Gates | Gate-policy/report hashes, evaluated metrics/support, staging evidence hash |
| Deployment | Previous and actual release/digest, target, configuration hash, timestamps, health outcome and rollback outcome |

Create append-only phase records referencing predecessor checksums. Preserve them as workflow artifacts and in durable release storage; GitHub artifact retention alone is insufficient. A checksum proves integrity relative to a trusted record; it does not establish that an arbitrary supplied manifest was authorized.

### Step 10 — Implement safe workflow handoffs

1. Use `workflow_run` only with explicit validation of successful conclusion, expected predecessor, repository, original trusted main event and originating SHA. Validate the original identity again through propagated evidence; later workflow context SHA is not original source identity.
2. Download artifacts from the exact predecessor run ID. Never select the newest artifact with the same name. Verify checksums and image namespace/digest before privileged use.
3. Permit manual reruns only with an existing validated release and prerequisites; manual inputs cannot bypass staging or select an arbitrary image.
4. Use separate concurrency groups for VM1 workload scheduling and production. Set production `cancel-in-progress: false`; allow an active rollout/rollback to finish. Host locking must cover manual administrative rollout too.
5. This four-stage chain uses three downstream `workflow_run` levels. Run monitoring/optional continuous training independently rather than adding another downstream stage [S7].
6. Use narrowly scoped job permissions: `contents: read` for checkout; `actions: read` for cross-run artifact retrieval where needed; `packages: write` only for image publication; `packages: read` for private pulls; `deployments: write` only for explicit deployment API writes. Grant other permissions only for a documented operation.

### Step 11 — Configure private registry access without personal tokens

Link GHCR packages to the project repository and grant the repository the required Actions access. Use each job’s temporary `GITHUB_TOKEN` to publish/pull; authenticate with `--password-stdin`, a job-specific temporary Docker configuration and guaranteed cleanup [S3]. Ensure the rollout helper uses the authenticated Docker client context without retaining the token. Never place this temporary token in persistent production `.env` files.

After an image is pulled, running cached containers does not require a valid registry token. Host recovery requiring an uncached private image needs a new authorized Actions job or an explicitly designed institutional read-only registry identity/mirror. Do not silently substitute a team member’s PAT. Retain current/previous images and test reboot with registry access unavailable.

### Step 12 — Implement project-specific gates

- **Data:** eligibility and 14/15/59/60-minute target boundaries; no outcome-derived predictors; temporal splits and train-only preprocessing; deterministic CI fixture.
- **Model:** dummy/logistic baseline and bounded challenger evaluation; macro-F1/severe recall and supported subgroup checks; protected final holdout is not repeatedly tuned against. Agree numerical gates from evidence; do not copy Iris’s accuracy threshold.
- **Serving:** raw BTS `instances`; exact three class strings; count/order/batch parity; unknown-category handling; structured invalid-input behavior; complete predictor parity before/after serialization.
- **Staging:** actual service ready, required tests executed, proposed resource limits measured, events recorded, manifest and loaded release agree. Unavailable services fail required tests rather than skip them.
- **Production:** exact staged digest, actual proxy-route smoke test, event persistence, bounded resource/latency checks and rollback proof. Immediate smoke tests establish operation, not future predictive accuracy.

## 6. Configuration values and proposed repository structure

Keep non-secret configuration versioned and secrets outside Git. Suggested names are contracts to implement, not environment variables guaranteed to exist in the application today.

| Proposed setting | Used by | Meaning |
| --- | --- | --- |
| `DEPLOYMENT_PROFILE=three_vm` | Infrastructure tooling | Chosen topology |
| `MLFLOW_TRACKING_URI` | VM1 training/registry jobs | Authenticated private tracking URL |
| `DATA_MANIFEST_PATH` | VM1 training | Immutable input manifest |
| `SERVING_IMAGE` | Staging/production tooling | `ghcr.io/brunosudu/laia-serving@sha256:DIGEST` |
| `RELEASE_ID`, `RELEASE_MANIFEST_PATH` | All release stages | Original candidate identity and evidence |
| `APP_ENV=staging` or `production` | API/events | Separate event namespace |
| `EVENT_INGEST_URL` | VM2 forwarding | VM3 authenticated HTTPS route |
| `EVENT_SPOOL_PATH`, `EVENT_SPOOL_MAX_BYTES` | API/forwarder | Durable location and measured capacity |
| `STAGING_URL`, `PRODUCTION_URL` | Gate jobs/probes | Actual proxy routes |
| `BACKUP_DESTINATION` | Local backup tooling | Approved off-host target |
| CPU/RAM/thread/retention limits | Compose and jobs | Measured per-service budgets; record exact keys after implementation |

```text
.github/workflows/1_continuous_integration.yml
.github/workflows/2_continuous_delivery.yml
.github/workflows/3_continuous_staging.yml
.github/workflows/4_continuous_deployment.yml
infra/three_vm/compose.tracking.yml
infra/three_vm/compose.staging.yml
infra/three_vm/compose.production.yml
infra/three_vm/compose.monitoring.yml
infra/three_vm/config.example.env       # placeholders, no secrets
infra/proxy/                           # reviewed proxy configuration
infra/monitoring/                      # dashboards, rules, timers
deploy/                                # validated rollout/rollback tools
configs/                               # data, features, training and gate policies
src/flight_delay/                       # shared predictor, training, API and monitoring
tests/                                 # actual project behavior and integration gates
docs/runbooks/                         # boot recovery, backup restore, credential rotation
```

## 7. Commissioning checklist and evidence register

Run in order; mark complete only with recorded evidence. All entries start **Not verified**.

| ID | Check | Owner | Evidence to retain | Status |
| --- | --- | --- | --- | --- |
| A01 | VM inventory, DNS, persistence and administrative access confirmed | IT | Completed inventory and approved route list | Not verified |
| A02 | Runner/GHCR dependencies reachable; unauthorized inbound ports blocked | Infrastructure | Connectivity and remote port-check results | Not verified |
| A03 | Repository protections and runner admission prevent untrusted execution | Repository admin | Settings record and negative admission test | Not verified |
| A04 | Docker services and runner services restart correctly after reboot | Infrastructure | Boot logs and health results per VM | Not verified |
| A05 | MLflow run/artifact/register/restore path works | ML owner | Run/version IDs and restore report | Not verified |
| A06 | Small flight candidate has complete source/data/config lineage | ML owner | Manifest/checksums and evaluation report | Not verified |
| A07 | Real VM1 staging matches production digest/runtime/resource limits and passes contract, parity and event checks with training paused | Application owner | Exact digest and executed test report | Not verified |
| A08 | Exact staged release deploys automatically to VM2 | Deployment owner | Four workflow run links and release records | Not verified |
| A09 | Evaluator-facing route works independently of developers’ VPN sessions | IT/application owner | Remote request/response and route confirmation | Not verified |
| A10 | Broken candidate cannot replace healthy production; rollback succeeds | Deployment owner | Failure drill and previous-release identity | Not verified |
| A11 | VM1 unavailable: cached production release restarts and predicts | Deployment owner | Controlled failure/recovery report | Not verified |
| A12 | VM3 unavailable: prediction events buffer and replay without duplication | Monitoring owner | Event count reconciliation and spool evidence | Not verified |
| A13 | VM2 unavailable: VM3 detects outage through approved alert path | Monitoring owner | Probe/alert and recovery evidence | Not verified |
| A14 | Released labels join original predictions; low-support groups reported honestly | ML/monitoring owner | Label coverage and subgroup report | Not verified |
| A15 | Off-host backups restore usable state within agreed objectives | Operations | Restore timing, integrity and recovered interval | Not verified |
| A16 | No personal credentials in repo/images/logs; service credential rotation tested | Infrastructure | Reviewed storage inventory and rotation record | Not verified |
| A17 | Spool full/disk pressure behavior and alerting tested | Application/operations | Explicit failure policy and test outcome | Not verified |

Checkpoint priority from the existing plan: complete baseline, tracking, automated pipeline, persistent serving and endpoint registration by **10 November 2026**, recording prediction events from the first evaluation release. Complete delayed-label/subgroup monitoring, failure drills and report evidence by **11 December 2026**. Optional DVC/continuous training follows the core path; retraining still passes the same gates and respects instructor rules for released future labels.

## 8. External configuration references

Reviewed 15 October 2026. Recheck these when installing rather than freezing commands to an unverified software version.

- **S1:** [GitHub self-hosted runner requirements and outbound destinations](https://docs.github.com/en/actions/reference/runners/self-hosted-runners).
- **S2:** [GitHub Actions secure use, self-hosted runner risks and trusted events](https://docs.github.com/en/actions/reference/security/secure-use).
- **S3:** [GHCR authentication, repository access and digest-based pulls](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).
- **S4:** [GitHub environments, protection rules and plan availability](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).
- **S5:** [Docker published ports and interface bindings](https://docs.docker.com/engine/network/port-publishing/) and [Docker firewall behavior](https://docs.docker.com/engine/network/packet-filtering-firewalls/).
- **S6:** [Docker Engine installation on Ubuntu](https://docs.docker.com/engine/install/ubuntu/); use the corresponding distribution-specific page if the allocated hosts differ.
- **S7:** [GitHub workflow_run semantics and chain limits](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run).

Section 9 supplies the ordered host commands and configuration recipes. The project application, Compose definitions and release helpers still need implementation where marked; do not treat a proposed endpoint or script as already available. Use A01–A17 to verify the real hosts.

## 9. Ordered provisioning and per-VM configuration procedure

This section consolidates the portal settings and SSH guidance from the conversation with the project plans. Execute commands **on the indicated VM**, not on a developer workstation unless explicitly stated. No commands below were executed against your servers during preparation. Replace uppercase placeholders; never paste them literally. Keep passwords/private keys outside project files. Existing password notes are not a secret-management solution; do not commit or copy them into this runbook.

### 9.1 Create or verify the VMs in the portal

1. Use the three rows in [1_VM-configs.md](1_VM-configs.md): Ubuntu Server 22.04; names `laia-dev`, `laia-prod`, `laia-monitor`; CPUs 6/2/2; RAM 8/4/4 GiB; total disk 50/25/25 GB; IPs .202/.230/.166 under 10.17.0.
2. Leave CPU topology/weight/cap at template defaults. If Max vCPUs is mandatory, match the assigned CPUs. Avoid memory ballooning below the assigned RAM; retain template defaults unless IT requires explicit fixed min/max values.
3. Add the departmental private network interface. Confirm with IT how the recorded IP is assigned (DHCP reservation/static configuration). Do not invent a gateway, subnet prefix or DNS server from the IP alone.
4. Select/verify the recorded disks: `laia-dev` for VM1, `laia-prod` for VM2, and `laia-monitoring` for VM3. Inspect template disks before adding capacity. VM1's **total** is 50 GB, not 50 GB added on top of its boot disk. If the boot template is fixed at 25 GB, use the approved additional disk to achieve the inventory total. Do not infer a guest device path from the portal disk name.
5. SSH accounts are already configured on all three VMs. Preserve existing access; no account creation or key injection step is needed for these hosts.
6. Leave ISO/DVD and Custom config unused unless IT supplies a required configuration. Enable boot after creation; enable auto power on if allowed. Share only with the intended project group; confirm the portal's sharing behavior. Create each VM separately.
7. Record the template/version, owner and console-recovery route. Do not recreate an already provisioned VM merely to follow this sequence.

### 9.2 First login and operating-system preparation — all VMs

Use your existing SSH account through the departmental VPN to access each VM. For example, substitute your configured username:

```bash
ssh YOUR_USERNAME@10.17.0.202
# Repeat for 10.17.0.230 and 10.17.0.166.
```

Verify the SSH host fingerprint against the VM console or IT record before accepting it. On each VM:

```bash
cat /etc/os-release
uname -m
nproc
free -h
lsblk -f
df -hT
ip -brief address
ip route
sudo apt update
sudo apt upgrade
sudo apt install -y ca-certificates curl git openssh-server ufw \
  htop unzip rsync jq openssl unattended-upgrades nginx apache2-utils
sudo systemctl enable --now ssh
sudo timedatectl set-timezone Europe/Lisbon
timedatectl status
```

Set exactly one hostname on the matching host:

```bash
# VM1 only:
sudo hostnamectl set-hostname laia-dev
# VM2 only:
sudo hostnamectl set-hostname laia-prod
# VM3 only:
sudo hostnamectl set-hostname laia-monitor
```

Review `/etc/hosts` and preserve localhost entries; update an existing `127.0.1.1` hostname entry if needed. Schedule a reboot if `/var/run/reboot-required` exists, then repeat login and resource checks. Record discrepancies rather than treating the portal allocation as proof of OS-visible capacity.

### 9.3 Verify SSH hardening — all VMs

SSH accounts are already set up; do not recreate users or replace their authorized keys. Keep an existing session and console recovery available while reviewing security settings. Confirm intended administrators can log in by key and use sudo where authorized. Inspect the current configuration first; if the following policy is not already enforced, configure `/etc/ssh/sshd_config.d/00-laia.conf` in accordance with institutional requirements:

```text
PubkeyAuthentication yes
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
X11Forwarding no
```

Inspect existing cloud-init/SSH snippets for conflicting values; OpenSSH generally uses the first value read. Do not blindly overwrite existing institutional settings. Validate the syntax and effective values [S8]:

```bash
sudo sshd -t
sudo sshd -T | grep -E 'permitrootlogin|passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication'
sudo systemctl reload ssh
```

Test a new key-based session **before closing the old one**. If Match blocks exist, inspect effective settings with `sshd -T -C user=YOUR_USERNAME,host=CLIENT_HOST,addr=CLIENT_IP`. Retain or disable the template bootstrap account only after confirming its institutional purpose. Keep at least two recoverable administrators. When someone leaves, remove their authorized key/account access and review sudo/runner permissions.

### 9.4 Firewall and TLS baseline — all VMs

Obtain **ADMIN_SOURCE_CIDR** (actual VPN/bastion source as seen by servers) and **EVALUATOR_SOURCE_CIDR** from IT. They are not necessarily your workstation's local address. Preserve IT management rules. On a newly provisioned host, with console recovery available:

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from ADMIN_SOURCE_CIDR to any port 22 proto tcp
sudo ufw allow from ADMIN_SOURCE_CIDR to any port 443 proto tcp
```

Add only the rules applicable to the host:

```bash
# VM1: VM3's HTTPS staging/tracking probes:
sudo ufw allow from 10.17.0.166 to any port 443 proto tcp
# VM2: evaluator and VM3 production probes:
sudo ufw allow from EVALUATOR_SOURCE_CIDR to any port 443 proto tcp
sudo ufw allow from 10.17.0.166 to any port 443 proto tcp
# VM3: VM2 event submission:
sudo ufw allow from 10.17.0.230 to any port 443 proto tcp
```

Only after substituting valid sources and preserving management access:

```bash
sudo ufw enable
sudo ufw status verbose
```

These rules govern host Nginx/SSH. This runbook binds container backends to **127.0.0.1** and uses host Nginx to avoid relying on UFW to protect Docker-published services. Do not publish backends as `0.0.0.0:PORT`; verify remotely, including IPv6 if enabled. If changing this pattern, implement the Docker-supported forwarding firewall policy with IT before exposure [S5]. Outbound is initially permitted for package/DNS/NTP/GitHub access; replace it with institutional egress rules if required.

Request DNS names and CA-issued certificates for tracking, staging, production, Grafana and ingestion. Install private keys under `/etc/laia/secrets` with root-only permissions, configure renewals and expiry alerts, and trust the issuing CA on clients/runners. Do not use `curl -k` as the verification procedure. Test from the actual evaluator network; private DNS/VPN access alone does not establish evaluator reachability.

### 9.5 Install and configure Docker Engine — all VMs

Use the official apt repository [S6]. These commands target **fresh Ubuntu 22.04** hosts. If Docker/containerd is already installed, inspect packages and workloads first and follow the official conflict-removal procedure; do not remove a runtime supporting existing services.

```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
LAIA_ARCH=$(dpkg --print-architecture)
printf 'deb [arch=%s signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu jammy stable\n' "$LAIA_ARCH" \
  | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo docker run --rm hello-world
sudo docker version
sudo docker compose version
```

Record installed versions on each host and upgrade through staging first. On a fresh install, create `/etc/docker/daemon.json` with:

```json
{
  "log-driver": "local",
  "log-opts": {"max-size": "10m", "max-file": "3"}
}
```

If the file exists, merge these keys; do not overwrite unrelated settings. Validate JSON with `sudo jq empty /etc/docker/daemon.json`, then restart Docker in a maintenance window. New logging defaults apply to newly created containers. Do not add all team members to the Docker group; Docker access is host-root-equivalent. Section 9.9 makes the runner privilege choice explicit.

### 9.6 Storage, permissions and boot behavior — all VMs

1. Compare `lsblk -f`, `findmnt` and `df -hT` against 50/25/25 GB. VM1 may have a separate 25 GB data disk; do not assume a device name or filesystem.
2. If a formatted data filesystem exists, identify its UUID and mount it at an empty `/srv/laia` before creating application state. Add its reviewed UUID/filesystem entry to `/etc/fstab`, test with `sudo mount -a`, and verify with `findmnt /srv/laia`. For an unformatted disk or unexpanded root filesystem, have IT confirm the device and growth/format procedure; do not format a guessed disk. A mount over existing files hides them, so migrate state deliberately if services already exist.
3. Make required data mounts a boot prerequisite for services. With a separate `/srv/laia`, add `RequiresMountsFor=/srv/laia` through `sudo systemctl edit docker` (under `[Unit]`), reload systemd, and test reboot. Do not let containers silently write into an unmounted fallback directory.
4. Create protected configuration and role-specific state directories:

```bash
sudo install -d -m 0755 /opt/laia /etc/laia /etc/laia/config /srv/laia
sudo install -d -m 0700 /etc/laia/secrets
sudo install -d -m 0750 /srv/laia/releases
# VM1 only:
sudo install -d -m 0750 /srv/laia/data /srv/laia/mlflow-artifacts /srv/laia/staging
# VM2 only:
sudo install -d -m 0750 /srv/laia/production /srv/laia/prediction-spool
# VM3 only:
sudo install -d -m 0750 /srv/laia/reports
```

Assign writable bind mounts to the actual container UID/GID after selecting images; do not use `chmod 777`. Use named volumes for PostgreSQL/Grafana/Prometheus if simpler. Containers need persistent mounts, `restart: unless-stopped`, health checks and retry behavior. Docker starts independently of Actions jobs; Actions should not be needed after every reboot to start a previously deployed service.

### 9.7 Shared proxy pattern and staged service creation

Implement the proposed Compose files from Section 6 in the actual project repository, review them, then install an approved copy under `/opt/laia`. There is no project application/Compose implementation in this planning folder. Commands referencing those files below are execution recipes **after the files exist**, not a claim they exist now.

Use host Nginx for TLS and bind backend ports to loopback. Template for one approved DNS name (replace paths, DNS and port):

```nginx
server {
    listen 443 ssl;
    server_name SERVICE_DNS;
    ssl_certificate /etc/laia/secrets/SERVICE.fullchain.pem;
    ssl_certificate_key /etc/laia/secrets/SERVICE.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    location / {
        proxy_pass http://127.0.0.1:BACKEND_PORT;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Save separate files in `/etc/nginx/sites-available`, enable them via symlinks in `sites-enabled`, remove the unused default site on a fresh host, run `sudo nginx -t`, and reload Nginx. Set payload/timeouts after agreeing evaluator limits. Protect tracking and UI endpoints with service authentication; do not accidentally add an evaluator-incompatible login requirement to `/classify`. Restrict administrative routes and protect `/metrics` from evaluator access. For staging's entire route, require VPN-source access and a staging service credential. Authentication can use host Nginx basic auth for this small project, with `sudo htpasswd -c /etc/laia/secrets/staging.htpasswd staging-service` and `auth_basic`/`auth_basic_user_file` in its server block; omit `-c` when adding more users. Grant Nginx worker read access to that specific file through a protected traversable directory, without opening access to unrelated secrets.

### 9.8 VM1 — MLflow, data, training and actual staging

Execute on **10.17.0.202** after the shared baseline.

1. **Tracking Compose:** define PostgreSQL with a named volume, `POSTGRES_DB=mlflow`, a dedicated user, a generated `POSTGRES_PASSWORD_FILE` Compose secret and `pg_isready` health check. Publish no database port. Define MLflow using a project-built, dependency-locked image with PostgreSQL driver and authentication support. Pin both final image digests. Budget initially PostgreSQL 512 MiB and MLflow 768 MiB, then measure; reserve host memory outside these budgets.
2. **Tracking configuration:** serve on container port 5000, publish only `127.0.0.1:5000:5000`; use PostgreSQL as tracking/registry backend and a persistent artifact volume. Configure MLflow with `--serve-artifacts --artifacts-destination /artifacts --default-artifact-root mlflow-artifacts:/`. In the chosen version, enable `--app-name basic-auth`, provide protected `MLFLOW_AUTH_CONFIG_PATH`, unique initial admin credentials and persistent auth database/secret key. See [MLflow authentication](https://mlflow.org/docs/latest/self-hosting/security/basic-http-auth/) and [CLI options](https://mlflow.org/docs/latest/api_reference/cli.html). Verify version-specific options with the locked image's `mlflow server --help`; never rely on legacy default admin credentials. Restrict allowed hostnames where supported. Do not expose a password-bearing backend URI in workflow logs.
3. **Tracking access:** add the TLS tracking proxy. Create separate training service credentials with required experiment/model permissions and individual UI accounts. Training does not receive database credentials. Test a run with a metric and artifact, register a candidate and download the artifact through the tracking service. Back up both tracking/auth state and artifacts.
4. **Data:** acquire the 24 historical months per `0_DATASET_PLAN.md`; begin with one pilot month, validate hashes/headers/eligibility and measure disk/RAM before bulk downloads. Mount data read-only into training and write outputs separately. Use chunked/projected reads. Keep protected final holdout separate from release selection.
5. **Training:** install the `flight-training` runner using 9.9. Run pinned training containers with `--cpus=4 --memory=4g` initially and model thread count at most 4. Avoid unbounded joblib/BLAS parallelism; set `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and model-specific thread settings consistently. Lower caps if host measurements require it.
6. **Staging:** implement `compose.staging.yml` with API on loopback 8001 and proxy route. Start with the same proposed API envelope as production: **1 CPU, 1 GiB RAM, one worker, one model thread**. These are starting values, not proven requirements. Keep both environments synchronized when benchmarks require a change. Mount a staging-only spool; configure `APP_ENV=staging` and a separate event namespace. Staging credentials and state must not mix with production.
7. **Validation:** pause training through a shared scheduling lock, pull the final serving digest, deploy staging, then test readiness, `/classify`, malformed requests, unfamiliar categories, batch order, model parity and event persistence. Save actual loaded release identity and executed test evidence.

Execution pattern once reviewed files and protected environment files exist:

```bash
cd /opt/laia
sudo docker compose --env-file /etc/laia/config/tracking.env -p laia-tracking \
  -f infra/three_vm/compose.tracking.yml config --quiet
sudo docker compose --env-file /etc/laia/config/tracking.env -p laia-tracking \
  -f infra/three_vm/compose.tracking.yml up -d
sudo docker compose --env-file /etc/laia/config/staging.env -p laia-staging \
  -f infra/three_vm/compose.staging.yml up -d
```

Do not print rendered Compose configuration containing secrets into job logs; `config --quiet` validates without dumping it. Use health checks and bounded readiness polling, not a fixed sleep or success after skipped tests.

### 9.9 Runner installation — VM1 and VM2

Configure GitHub protections in Step 3 **before** enabling these services. On VM1 create `runner-training` and `runner-staging`; on VM2 create `runner-production`. Example, repeated for the applicable account:

```bash
sudo adduser --disabled-password --gecos '' runner-training
sudo install -d -m 0700 -o runner-training -g runner-training /opt/actions-training
```

1. Open repository Settings → Actions → Runners → New self-hosted runner. Choose Linux and actual CPU architecture. Download/extract the exact package and verify the checksum using GitHub's displayed instructions **inside that account's directory**.
2. Run GitHub's displayed registration command as that runner user, not root. Give it a unique name (`laia-dev-training`, `laia-dev-staging`, `laia-prod-deploy`) and the corresponding role label. Supply the one-time registration token interactively; do not retain it in project scripts/history.
3. In that runner directory, use its supplied service installer: `sudo ./svc.sh install runner-training`, then `sudo ./svc.sh start` and `sudo ./svc.sh status`. Substitute the right account for each runner. Verify the systemd service survives reboot and updates remain enabled.
4. **Concrete initial privilege choice:** for the simple local Docker deployment described here, add only the appropriate trusted runner accounts to the Docker group (`sudo usermod -aG docker runner-training`, etc.) and restart their runner services. This is an explicit host-root-equivalent trust decision. VM1 training and staging are not isolated from one another by accounts when both control Docker. Do not attach these runners to untrusted/fork jobs. If departmental policy disallows this access, implement and test the narrow administrator-owned helper/rootless alternative from Step 4 before enabling deployment; do not grant blanket passwordless sudo as a substitute.
5. Job YAML must use the specific role label; restrict approved repositories/workflows through supported runner-group policies and protected review. Broad labels or environment secrets alone cannot prevent a malicious workflow already authorized to execute on a host from abusing host access.
6. For GHCR, use job-scoped Docker login with temporary `DOCKER_CONFIG`, `GITHUB_TOKEN` and `packages: read`/`write` as appropriate. Pull/cache the image before discarding credentials; clean up Docker auth in an always-run final step. Use runner-owned operational directories with no human private keys.

### 9.10 VM2 — production API, event spool and release lifecycle

Execute on **10.17.0.230**.

1. Implement `compose.production.yml`: API image supplied as required `SERVING_IMAGE` digest, non-root application user, loopback `127.0.0.1:8000:8000`, persistent spool mount with matching UID/GID, `restart: unless-stopped`, bounded logs, readiness health check and one worker/model thread. Start with the **same 1 CPU / 1 GiB API limits as staging**; measure actual peak use. Reserve memory for OS, proxy, runner, forwarder and rollout overlap.
2. Keep the complete predictor inside the pinned serving image. Configure `APP_ENV=production`, actual release ID and VM3 HTTPS ingestion URL. Implement secret-file ingestion credentials rather than expecting an invented environment variable to exist automatically.
3. Implement durable append/queue behavior in the application and a bounded forwarder: stable event IDs, durable acknowledgement, retries and deduplication. Configure maximum spool bytes/retention from measured event size and outage budget. Test disk exhaustion explicitly. Do not log API success as a substitute for writing prediction evidence.
4. Add the production TLS proxy, permit the evaluator's agreed source/route and protect internal metrics/admin endpoints. Confirm whether the evaluator requires authentication and how it supplies it before configuring inference authentication.
5. Install the production runner per 9.9. It receives release manifests and digest references; it does not train or resolve mutable registry aliases.
6. Implement the reviewed rollout tool: validate trusted release/evidence → acquire host lock → record previous release → pull candidate by digest → start candidate on alternate loopback port → wait for readiness → contract/smoke check → switch/reload validated proxy config → probe actual route → record deployed state. On failure, restore prior proxy/container and return a failing workflow outcome. Never run arbitrary shell content from a manifest.
7. Retain both release images/configurations and state-format compatibility. If memory cannot fit both candidates, select and document a controlled restart; staging must exercise that same procedure. Do not roll back a database/spool schema blindly when an older release cannot read it.
8. Test boot without GitHub, then with VM1 unavailable, and test failed-candidate rollback. A stopped process must not erase local predictions.

Initial launch pattern after files exist (later automated by the rollout helper):

```bash
cd /opt/laia
sudo docker compose --env-file /etc/laia/config/production.env -p laia-production \
  -f infra/three_vm/compose.production.yml config --quiet
sudo docker compose --env-file /etc/laia/config/production.env -p laia-production \
  -f infra/three_vm/compose.production.yml pull
sudo docker compose --env-file /etc/laia/config/production.env -p laia-production \
  -f infra/three_vm/compose.production.yml up -d
```

For private pulls, authenticate the same Docker client context that executes `pull`. A sudo command does not automatically inherit runner-owned Docker credentials; the production workflow should run its Docker operations consistently as the authorized runner, with an explicitly controlled temporary `DOCKER_CONFIG`.

### 9.11 VM3 — monitoring, ingestion and delayed-label analysis

Execute on **10.17.0.166**.

1. Implement `compose.monitoring.yml` with separate persistent volumes for event PostgreSQL, Prometheus and Grafana; pin all images. Publish Grafana only on `127.0.0.1:3000`, Prometheus on `127.0.0.1:9090` only if host access is needed, and ingestion on `127.0.0.1:8080`. Keep PostgreSQL and Alertmanager internal unless a specific local access need is recorded.
2. Create separate database roles for event writer, label/report processing and backups; the API ingestion service does not use a PostgreSQL superuser. Use schema migrations, uniqueness on stable event ID and idempotent label import. Authenticate production ingestion with a dedicated service credential, verify it on VM3, and acknowledge only after commit.
3. Configure Grafana authentication, disable anonymous access and replace bootstrap admin credentials before use. Configure the ingestion/Grafana TLS host proxies. Restrict ingestion to VM2 and authorized test sources; staging traffic needs a separate identity/namespace and an explicit allow rule if forwarded to VM3.
4. Install a host exporter as a system service on VM1/VM2 (e.g. the distribution's `prometheus-node-exporter`), configure its listener and permit port 9100 only from `10.17.0.166`. Verify effective bind/firewall behavior remotely. Add VM3's own host metrics locally. Do not mount the Docker socket into a metrics container by default.
5. Configure Prometheus scrape targets using private IPs for host exporters and HTTPS DNS names for protected application metrics. Use scoped scrape credentials/CA files. Add a blackbox exporter or independent HTTP probe job for the actual production proxy; scraping `/metrics` is not equivalent to testing `/classify` reachability.
6. Start with 15-second scrapes, at most 7-day metric retention and a measured retention-size cap (e.g. 2 GB) that leaves room for the database, images and OS. These are initial operational settings to tune. Bound report memory/parallelism; begin with one report at a time.
7. Provision dashboards/rules from versioned files: host disk/RAM/CPU, service availability, latency/errors, spool backlog, ingest failures, label coverage, class support, airline/origin degradation and reference-versioned drift. Avoid request/flight IDs as metric labels. Add disk pressure alerts before space is exhausted.
8. Implement a label/report container command using the shared Python package and locked dependencies. Schedule it using a systemd oneshot service and timer, with `Persistent=true`, a non-overlap lock, bounded resources and a nonzero failure exit. Supply credentials only to that job. Record report outputs, reference hashes, join reconciliation and last successful run. Exact command names depend on the application implementation; do not install a timer calling an absent module.
9. Configure Alertmanager with an approved destination and protected credentials; verify notification delivery using a controlled test. No automated drift-to-production promotion. An optional retraining request uses the same trusted delivery/staging/deployment gates.

Once the reviewed files exist:

```bash
cd /opt/laia
sudo docker compose --env-file /etc/laia/config/monitoring.env -p laia-monitoring \
  -f infra/three_vm/compose.monitoring.yml config --quiet
sudo docker compose --env-file /etc/laia/config/monitoring.env -p laia-monitoring \
  -f infra/three_vm/compose.monitoring.yml up -d
```

### 9.12 Backups, updates and final commissioning

1. Select an approved off-host backup destination and identity. Document data-loss/recovery objectives. Until a destination is configured and tested, backups remain incomplete.
2. For each PostgreSQL service, schedule a database-consistent logical dump (e.g. `pg_dump -Fc` through `docker compose exec -T`) with its protected backup role. Store output in a restrictive staging directory, check command success and transfer it to the backup destination. Do not pass passwords on the command line or archive live PostgreSQL data directories as a logical backup.
3. Back up MLflow auth/tracking metadata plus matching artifacts, configuration and release records; back up event/label databases and dashboards/rules/reports. For mutable artifact stores/spools, use a documented consistent snapshot/quiesce procedure. Encrypt/restrict any secret backups separately. Retain a checksum manifest and a success/failure log.
4. Restore into isolated databases/volumes, run `pg_restore` using the correct version, validate MLflow artifact downloads and prediction/label counts, then measure restore time. Never rehearse by overwriting production.
5. Configure Ubuntu security updates with `sudo dpkg-reconfigure -plow unattended-upgrades`; review its policy and notification settings. Coordinate reboots instead of enabling unexpected production restarts. Test Docker/service image updates in staging and preserve the old release before production rollout.
6. Inspect `sudo ss -lntup`, `sudo ufw status verbose`, `sudo docker ps`, disk usage, restart policies and effective CPU/RAM limits. Verify from another VM that database/backends are inaccessible while intended HTTPS routes work.
7. Execute A01–A17: negative runner admission, complete four-stage release, actual evaluator route, monitoring outage/replay, production outage detection, failed rollout/rollback, per-host reboot and off-host restore. Save evidence outside temporary runner workspaces.

**Infrastructure can be bootstrapped now using 9.1–9.6.** Before services can be commissioned, the team must implement/review the Compose files, locked service images, Python API/event/monitoring behavior and validated rollout tooling described in 9.7–9.11. This runbook specifies how to configure and verify those components without pretending the planning folder already contains their implementation.

Additional references: **S8:** [Ubuntu OpenSSH server configuration and validation](https://ubuntu.com/server/docs/how-to/security/openssh-server/). MLflow links in 9.8 are version-sensitive primary documentation; review them against the selected locked image.

## 10. Connect BrunoSuDu/LAIA and adapt the professor's Actions tutorial

Target repository: **[BrunoSuDu/LAIA](https://github.com/BrunoSuDu/LAIA)**. Settings links below require repository-administrator access. The remote repository contents, visibility and default branch could not be verified through the available web access on 16 October 2026; do not interpret this as proof that the repository is missing or private. Verify them while signed in. `main` below is the selected release-branch convention; if the actual branch differs, use the verified branch consistently in protections, triggers and admission checks.

Tutorial: [joaoplay/laia-tutorial](https://github.com/joaoplay/laia-tutorial). The existing project analysis reviewed commit `5649bc3c69728c98195227b977a36b80ab232660`; keep that snapshot as the reference for the specific findings in [1_TUTORIAL_REPOSITORY_ANALYSIS.md](../planning/1_TUTORIAL_REPOSITORY_ANALYSIS.md). The tutorial README was consulted again for its setup steps. Do not assume its current main branch is identical to the reviewed snapshot.

### 10.1 Where GitHub connects and where it does not

| Location | Repository connection and responsibility |
| --- | --- |
| Developers' computers | Each member clones LAIA using their own GitHub authorization and submits reviewed changes. Existing VM SSH access is a separate identity system. |
| GitHub-hosted runners | Check out LAIA using job-scoped `GITHUB_TOKEN`; run PR tests and trusted image builds. No departmental VPN credentials. |
| VM1 `10.17.0.202` | Two repository-scoped runner registrations: training and staging. Both initiate outbound HTTPS to GitHub. Workflow checkout uses temporary tokens; no personal GitHub login on the service account. |
| VM2 `10.17.0.230` | Repository-scoped production runner. Pulls the tested serving digest and applies persistent deployment locally. No GitHub-to-VM inbound SSH connection. |
| VM3 `10.17.0.166` | Initially no Actions runner. Local monitoring/report timers use reviewed configuration installed from a trusted release bundle. No repository read/write token required for ordinary monitoring. |

The repository is hosted under a personal owner, so do not assume organization runner groups are available. Repository-scoped registration limits the repository, but not which collaborator can propose malicious workflow code. Verify branch/workflow review controls and supported plan features before enabling privileged runners. If the required isolation cannot be enforced, use an appropriately controlled organization or separately enforced deployment gateway; private visibility alone is insufficient.

### 10.2 Prepare the project repository on a developer computer

1. Sign in to GitHub as your own member account. Confirm BrunoSuDu has granted all four members the appropriate repository access; avoid granting administration to everyone by default.
2. Clone the repository into a development folder. With already configured GitHub SSH authorization:

```bash
git clone git@github.com:BrunoSuDu/LAIA.git
cd LAIA
git remote -v
git branch --show-current
git switch -c infra/three-vm-actions
```

GitHub must know the public key used for this GitHub SSH connection; having that key authorized on your VMs does not automatically authorize GitHub access. Alternatively clone over HTTPS using your personal credential manager, without copying credentials to VMs. Do not embed a token in the remote URL.

3. Inspect existing `.github/workflows`, `training`, `serving`, tests, lockfiles and Dockerfiles before adding anything. Integrate existing files rather than replacing them wholesale. This runbook's planning folder is not itself a verified checkout of LAIA.
4. Use the tutorial as a reference. If importing files, inspect the reviewed snapshot in a separate checkout, preserve attribution and clarify reuse terms as identified in the tutorial analysis. Do not copy its `.git` directory, Iris assets, credentials or owner-specific deployment values into LAIA.
5. Implement the proposed `infra/`, `deploy/` and flight-specific package/test structure from Section 6. Put the four workflow files under `.github/workflows/` at the **LAIA repository root**, not under this planning document's `Project/` directory.
6. Commit reviewed configuration and open a PR. Keep full BTS data, MLflow artifacts, private keys, `.env` secrets and VM password notes outside Git/build context. Review `.gitignore` and `.dockerignore` before pushing. Do not run `git add .` over an unaudited planning folder containing credentials.

### 10.3 Configure repository Actions, variables and secrets

1. Open [Actions settings](https://github.com/BrunoSuDu/LAIA/settings/actions). Enable Actions and the reviewed Actions policy. Set workflow default permissions to **read repository contents**, then grant additional permissions per job. The tutorial's broad write default and PR creation/approval setting are not necessary for this deployment. Keep workflow PR approval disabled unless a separate authorized feature needs it.
2. Open [branch settings](https://github.com/BrunoSuDu/LAIA/settings/branches) or the repository rulesets UI. Protect the actual release branch, require hosted CI and reviewed changes, and review workflow/deployment/lockfile changes. Verify the available GitHub plan supports the intended enforcement.
3. In Settings → Secrets and variables → Actions → Variables, define:

| Variable | Value / how to choose |
| --- | --- |
| `REGISTRY` | `ghcr.io` |
| `TRAINING_IMAGE_NAME` | `brunosudu/laia-training` |
| `SERVING_IMAGE_NAME` | `brunosudu/laia-serving` |
| `MLFLOW_TRACKING_URI` | Actual TLS tracking DNS URL proxied to VM1; never a fictitious hostname or disabled TLS validation |
| `MLFLOW_EXPERIMENT_NAME` | `flight-delay-classification` |
| `MLFLOW_MODEL_NAME` | `flight-delay-model` |
| `STAGING_URL` | Approved TLS staging URL on VM1 |
| `PRODUCTION_URL` | Approved evaluator-facing TLS URL on VM2 |
| `DEPLOYMENT_PROFILE` | `three_vm` |

Names for image variables are project conventions to wire into the adapted workflows. GHCR image paths must be lowercase even though the repository owner/name is `BrunoSuDu/LAIA`. URLs remain prerequisites until DNS/certificates/routes are configured; an IP address alone does not guarantee a certificate valid for that address.

4. Create `training`, `staging`, `production` environments where the plan supports them. Limit allowed deployment branches. For automatic promotion, human approval is optional; automated gates and protected code review still apply. A referenced environment must be configured before relying on it for protection.
5. Add **service** MLflow credentials to training and, only if needed, the narrowly scoped registry-promotion job. The tutorial calls secrets `MLFLOW_USERNAME` and `MLFLOW_PASSWORD`; MLflow clients expect `MLFLOW_TRACKING_USERNAME` and `MLFLOW_TRACKING_PASSWORD`. Explicitly map them in the job environment. Do not assume differently named secrets are automatically recognized.
6. Keep VM database passwords and production ingestion credentials in host secret files, not repository-wide secrets. Staging smoke credentials belong only to staging. A packaged production predictor needs no MLflow credential at startup. If a post-rollout alias update needs MLflow access, run a separate scoped job on VM1 after receiving verified VM2 deployment evidence; no VM2-to-MLflow dependency is assumed by the network table.
7. Do not manually create `GITHUB_TOKEN`; GitHub supplies it per job. Do not add anyone's VPN password, GitHub password, private SSH key or PAT for routine deployment.

### 10.4 Register exactly three runner services against LAIA

Use [LAIA runner settings](https://github.com/BrunoSuDu/LAIA/settings/actions/runners) → New self-hosted runner for **each row**. The download/checksum/version commands must come from the live GitHub setup page for the actual architecture. Follow Section 9.9 for users, directories and Docker privilege boundaries.

| Host | Service account / directory | Registration name | Custom label |
| --- | --- | --- | --- |
| VM1 | `runner-training` / `/opt/actions-training` | `laia-dev-training` | `flight-training` |
| VM1 | `runner-staging` / `/opt/actions-staging` | `laia-dev-staging` | `flight-staging` |
| VM2 | `runner-production` / `/opt/actions-production` | `laia-prod-deploy` | `flight-production` |

After downloading/extracting/verifying the runner under its owning account, register it from that directory. Example for VM1 training, as `runner-training`:

```bash
./config.sh --url https://github.com/BrunoSuDu/LAIA \
  --name laia-dev-training --labels flight-training --work _work
# Enter the short-lived registration token at the prompt.
```

Repeat with each row's account/directory/name/label. Then, from that directory as an administrator:

```bash
sudo ./svc.sh install runner-training
sudo ./svc.sh start
sudo ./svc.sh status
```

Use `runner-staging` or `runner-production` for the other services. Never install the application runner as root. Ensure the runner account's directory remains protected. Verify all three appear online in LAIA runner settings; reboot once to prove service persistence. No fourth runner or VM3 runner is needed initially.

Installing a runner does not deploy the application. Each workflow still needs the role routing, trusted admission, commands and persistent Compose state described below.

### 10.5 Map the professor's four workflows to these VMs

Preserve the recognizable workflow display names if retaining the tutorial chain: `1 - Continuous Integration`, `2 - Continuous Delivery`, `3 - Continuous Staging`, `4 - Continuous Deployment`. The `workflow_run.workflows` values must match the predecessor's YAML **name**, not its filename. Verify actual names in the imported snapshot before wiring them.

| File | Prepare the Actions jobs | VM-specific setup it consumes |
| --- | --- | --- |
| `1_continuous_integration.yml` | PR/main/manual validation on `ubuntu-latest`; frozen dependency install, real flight fixture tests, image build checks. Only admitted trusted main runs publish training images with `packages: write`. | No private VM dependency for unit tests. Publish `ghcr.io/brunosudu/laia-training`, record digest and original source SHA. |
| `2_continuous_delivery.yml` | Validate successful trusted CI provenance; route training to `[self-hosted, linux, flight-training]`; check out the original tested SHA with `persist-credentials: false`; pull training digest; run bounded training and quality gates; build final predictor-containing serving image; publish it with a temporary token. | VM1 data/artifact mounts, tracking TLS/credentials, Docker, fixed thread/resource budgets and shared training/staging lock. Register candidate only; record release manifest and image digest. |
| `3_continuous_staging.yml` | Admit exact delivery output; use `[self-hosted, linux, flight-staging]`; acquire the VM1 workload lock, ensure training is paused/finished, install the approved configuration and deploy the candidate digest; run actual readiness/contract/parity/event/load gates. | VM1 staging Compose project, proxy/certificates, separate spool/credentials and same inference limits as production. Persist staging evidence; fail unavailable-service tests. |
| `4_continuous_deployment.yml` | Admit exact staging output; use `[self-hosted, linux, flight-production]`; serialize production, verify manifest and invoke reviewed rollout/rollback tooling; verify actual production route; save evidence. | VM2 preinstalled Docker/proxy/secrets/spool, retained previous release and production Compose configuration. No training, no rebuild and no default moving alias resolution. |

For three chained handoffs, use the release-manifest and admission rules in Steps 9–12. Do not rely on a later `github.sha` to identify the original trained release. On manual reruns validate an explicit existing release and its predecessor evidence; the tutorial's success-only condition does not implement this manual path automatically. Route all PR execution to hosted runners, never privileged follow-on jobs derived from untrusted PR artifacts.

Required adaptations from the tutorial:

1. Replace Iris training/random split/accuracy-only selection with the flight eligibility, legal features, chronological validation and project quality policy.
2. Replace `/predict` with the required raw-record `/classify` contract and real readiness behavior. Tests must exercise actual project modules, and required E2E checks must fail if unavailable.
3. Replace `permissions: write-all` and blanket repository write defaults with job-specific grants. Publish neither packages nor candidate releases from untrusted events.
4. Replace temporary hosted-runner staging/production containers with persistent Compose services on VM1/VM2. Do not copy the sample hard-coded `deploy.sh` unchanged.
5. Promote the exact serving digest/model tested in staging. Image tags and MLflow aliases are visibility pointers; do not use them independently to choose deployed assets.
6. Add event durability, monitoring and rollback; these are project capabilities beyond the tutorial's baseline.

### 10.6 GHCR access and configuration delivery to VMs

1. Publish images from LAIA Actions using job-scoped `GITHUB_TOKEN`, `contents: read` and `packages: write`. Add the OCI source label `org.opencontainers.image.source=https://github.com/BrunoSuDu/LAIA` during builds.
2. In the resulting package settings, verify LAIA has Actions access. Pull jobs need `packages: read`; if a package pre-existed under the owner, explicitly grant the repository the necessary package access. Packages may remain private; the tutorial's suggestion to make them public is not required.
3. Authenticate as `${{ github.actor }}` with `${{ github.token }}` passed through job environment and `docker login --password-stdin`. Use a temporary runner-owned `DOCKER_CONFIG` for that job; cleanup in an always-run step. Do not echo or persist credentials, and use the same authorized client context for pull and deploy.
4. Check out the **validated release SHA** in the Actions workspace for approved deployment configuration, using `actions/checkout` pinned to a reviewed full commit SHA and `persist-credentials: false`. Copy reviewed configuration to the persistent deployment location or extract a verified release bundle; do not run production directly from a temporary checkout that cleanup will remove. Keep host secrets outside that copy.
5. Use the verified SHA for repository configuration too, not `git pull main` on the server during rollout. Record configuration hashes. Once pulled, Docker restarts cached images without repository credentials. Preserve current/previous images; registry outage recovery is addressed in Step 11.
6. For VM3's initial configuration, an administrator can copy a verified non-secret release bundle over existing SSH access. Install its monitoring Compose/config files under `/opt/laia`, retain the bundle's commit/hash and create host secrets locally. VM3 does not need a persistent developer GitHub credential or automatic `git pull`.

### 10.7 First connection test, then activate the complete pipeline

Before testing the real chain, add a temporary diagnostic workflow through a reviewed change on the verified trusted release branch. Example file `.github/workflows/verify-vm-runners.yml`:

```yaml
name: Verify VM runners
on:
  workflow_dispatch:
permissions: {}
jobs:
  verify:
    if: github.repository == 'BrunoSuDu/LAIA' && github.ref == 'refs/heads/main'
    strategy:
      max-parallel: 1
      matrix:
        role: [flight-training, flight-staging, flight-production]
    runs-on: [self-hosted, linux, '${{ matrix.role }}']
    timeout-minutes: 5
    steps:
      - name: Verify host and Docker
        shell: bash
        run: |
          set -euo pipefail
          hostname
          id -un
          docker version --format '{{.Server.Version}}'
          docker compose version
```

This diagnostic assumes the explicitly selected Docker-group runner privilege from 9.9. For a helper/rootless design, replace the Docker probe with that design's supported diagnostic. The trusted-branch condition reduces accidental misrouting; repository review/admission policy must stop unauthorized workflow changes. It is not a standalone isolation mechanism. Test only when runners are idle.

Run from [LAIA Actions](https://github.com/BrunoSuDu/LAIA/actions), select `Verify VM runners`, choose the trusted branch and dispatch. Expect VM1 twice (different accounts) and VM2 once. A queued job usually means runner offline/label mismatch/policy restriction; a Docker permission error means the service has not acquired the intended access or needs restart. Inspect its service journal locally; never print environment/secrets as a diagnostic. Remove the temporary workflow after commissioning if no longer needed.

Next activate the real chain in this order:

1. Enable hosted CI and verify PR failure/success behavior without VM access.
2. Merge a trusted main change and verify training image publication and package access.
3. Enable admitted delivery on VM1 using a small bounded flight fixture first; verify MLflow and release manifests.
4. Enable actual VM1 staging and strict release gates; deliberately fail one check to prove production cannot run.
5. Enable VM2 rollout; first establish a known-good release, then test candidate failure and rollback. Confirm the exact staged digest is running after a successful release.
6. Confirm VM3 collection, prediction replay and delayed-label reporting; exercise A01–A17 before evaluator registration.

These instructions configure the repository-to-VM connection and tutorial adaptation. The live repository settings, actual workflow implementation and server execution remain unverified until the team performs the steps and records evidence. This update changes local documentation only; it does not register runners or modify GitHub.
