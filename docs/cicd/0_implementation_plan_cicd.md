# CI/CD implementation plan based on the professor's tutorial

> **Implemented architecture, 8 December 2026:** use the
> [current workflow/source map](2_CICD_SUMMARY.md) and [README](../../README.md#pipeline-configurations-variables-and-data-splits).
> This October document is retained planning history, including its original
> repository name, alternative topologies, proposed tooling and CT gates.
> The implemented chain uses local frozen training exports, VM1 self-hosted CI, VM1 Q4
> inference/registration and staging, then automatic matching-tree promotion on
> a reviewed main push. It does not implement all proposed scans, training jobs
> or monitoring-triggered retraining described below.

> Infrastructure authority, updated 16 October 2026: use [1_VM-configs.md](../vm/1_VM-configs.md) for actual VM resources/IPs and [THREE_VM_CONFIGURATION_SHEET.md](1_THREE_VM_CONFIGURATION_SHEET.md) for consolidated provisioning, security and per-VM setup. Older sizing hypotheses and generic hostnames below are planning history, not the selected allocation.

> Target repository: [BrunoSuDu/LAIA](https://github.com/BrunoSuDu/LAIA). Section 10 of the consolidated configuration sheet gives repository settings, tutorial adaptations, role-specific runner registration and a first-connection diagnostic. Live repository contents/settings have not been verified through authenticated access.

Created: 13 October 2026. Scope: implementation planning only; no workflows, application code or VM services are created by this document.

Tutorial reference: [joaoplay/laia-tutorial](https://github.com/joaoplay/laia-tutorial), reviewed snapshot `5649bc3c69728c98195227b977a36b80ab232660`. Use this snapshot as the starting reference, not an unrecorded moving main branch. Companion documents: [overall implementation plan](../planning/0_IMPLEMENTATION_PLAN.md) and [tutorial analysis](../planning/1_TUTORIAL_REPOSITORY_ANALYSIS.md).

## 1. Objective and boundaries

Adapt the tutorial's four stages—continuous integration, continuous delivery, continuous staging and continuous deployment—into an auditable flight-delay pipeline. Preserve the educational progression while replacing its Iris data, random validation, generic API and temporary-runner deployment.

The complete path must demonstrate: trusted source change → reproducible containerized training → measured candidate selection → registered model → actual staging validation → persistent production deployment → monitoring and recovery evidence.

Mandatory project constraints remain:

- Initial model development uses eligible 2022–2023 BTS flights; exclude cancelled/diverted flights and invalid arrival-delay labels.
- Predictor inputs must be available before scheduled departure. Eventual arrival delay supplies the label, not a predictor.
- POST `/classify` accepts raw BTS records under `instances` and returns ordered `classifications` using the three specified strings.
- GitHub/GitHub Actions, tracked experiments/model versions, automation, Docker serving, delayed-label monitoring and airline/origin-airport analysis are required.
- DVC and automated continuous training are optional extensions after the mandatory path works.

The overall plan governs detailed EDA, H-tests, scaling, PCA/LDA, temporal validation, ROC/PR analysis and VM setup. This document explains how those activities become controlled automation stages. Instructor clarification still determines evaluator schema, limits, registration route and permission to retrain on released future rounds.

## 2. Architecture and execution placement

| Location | Responsibilities | Exclusions |
| --- | --- | --- |
| Local computers | Development, exploration, small tests, Git commits/PRs | No untracked edits to deployed staging/production |
| GitHub-hosted runners | PR CI, small training checks, container build/scan and trusted image publication where practical | No direct dependency on private DEI MLflow for unit tests |
| VM1: dev infrastructure/staging | MLflow/PostgreSQL/artifacts/data, trusted training runner, actual staging deployment/tests | No general production credentials in training jobs |
| VM2: production | Trusted deploy runner/agent, proxy/API, pinned predictor and local event buffer | No training or general PR execution |
| VM3: monitoring | Scraping/dashboards/alerts, durable event/label store, drift/performance reports | No unrestricted production promotion credentials |

Support **two complete deployment profiles**: `three_vm` (recommended when resources permit) and `two_vm` (resource-conscious alternative). Both retain actual staging, persistent production, experiment tracking, monitoring and the four workflow stages. Selecting two VMs must not disable a required project capability. The table above describes `three_vm`; the explicit alternatives and setup procedures below govern both profiles.

### 2.1 Profile and workflow placement matrix

| Service/job | Three VMs | Two VMs |
| --- | --- | --- |
| PR checks and lightweight CI | GitHub-hosted runners | GitHub-hosted runners |
| Training, data and MLflow/artifacts | VM1 | VM1 |
| Delivery workflow / candidate selection | VM1 trusted training runner | VM1 trusted training runner |
| Staging API and staging workflow | VM1, separate staging project | VM1, separate staging project |
| Production API and deployment workflow | VM2 | VM2 |
| Local production prediction spool | VM2 persistent volume | VM2 persistent volume |
| Event ingestion and prediction/label database | VM3 | VM2, separate monitoring project/database |
| Prometheus, Grafana, Alertmanager | VM3 | VM2, separate monitoring project |
| Drift/performance report jobs | VM3, resource-limited | VM2, resource-limited/off-peak; optional heavy offline reports on VM1 with controlled read-only data access |
| Independent production availability observation | VM3 probes VM2 | Lightweight VM1 probe checks VM2 and uses an independent notification route |
| Optional CT execution | VM1, requested through trusted workflow | VM1, requested through trusted workflow |

Two-VM layout: VM1 is shared development infrastructure/staging; VM2 is production plus monitoring. Monitoring and inference remain separate services with distinct state and resource limits, but share host failure and disk/resource risks. Three VMs separate monitoring from production; each host still represents a single point of failure for its role. Neither profile provides automatic production failover.

### 2.2 Common preparation before choosing the profile

1. Confirm DEI allocations, supported OS/architecture, persistent disks, SSH/VPN access, private DNS/IPs, outbound GitHub/GHCR connectivity and evaluator-to-VM2 route. Use the actual approved network rather than assuming public access.
2. Establish host/service/runner identities, time synchronization, approved patch windows and administrative access. Install Docker/Compose and Git where the runners need it; record tested versions.
3. Define persistent storage for MLflow metadata/artifacts, data manifests, release records, event spools, monitoring databases/reports and backups. Use separate databases/users for MLflow and prediction/label storage.
4. Restrict private tracking, metrics and ingestion routes; keep database ports internal and evaluator access behind the production proxy. Test published-container firewall behavior from another host. Compose DNS names work within their configured network, not automatically between VMs or separate Compose projects.
5. Configure trusted runner routing, per-job permissions and separate training/staging/production credentials. Keep PR jobs on hosted runners; Docker-capable internal runners may have privileged host access and must not execute untrusted contributions.
6. Set CPU/RAM/disk/log-retention budgets, health checks, restart behavior and thread limits. Plan an off-host backup destination and demonstrate restoration, not just backup creation.

Initial sizing hypotheses, to benchmark rather than treat as requirements: VM1 4–8 vCPUs/16–32 GB RAM; isolated VM2 2–4 vCPUs/8–16 GB; VM3 2–4 vCPUs/4–8 GB. For two VMs, budget VM2 for inference, databases, scraping, reporting and overlapping rollout containers together; provision more capacity or reduce monitoring workload/retention if measurements require it.

### 2.3 Three-VM setup sequence

1. **VM1 tracking:** deploy MLflow with PostgreSQL and server-accessible persistent artifacts; verify experiment creation, model registration, artifact download and backup restore.
2. **VM1 training:** attach versioned BTS data, install the restricted training runner and prove a bounded containerized run logs full lineage. Reserve resources for tracking/staging.
3. **VM1 staging:** create a separate inference/proxy project, staging configuration and event namespace; deploy a pinned test release and verify the real contract. Schedule heavy training and staging load tests separately.
4. **VM2 production:** provision inference/proxy, deployment runner/agent, release records and durable spool; prove restart persistence and that a packaged predictor loads without VM1 availability.
5. **VM3 monitoring:** provision ingestion/prediction-label storage, Prometheus/Grafana/Alertmanager and report jobs with persistent volumes. Protect interfaces and version dashboards/alert rules.
6. **Connect evidence:** allow VM3 to scrape/probe VM1/VM2 and VM2 to forward events to authenticated VM3 ingestion. Use stable IDs, durable acknowledgements, retry/backoff and deduplication. Observe spool capacity; define failure behavior on exhaustion instead of silently losing records.
7. **Wire workflows:** hosted CI → VM1 delivery → VM1 actual staging → VM2 exact-release rollout. Report jobs run on VM3; CT requests route to VM1 and still pass the existing gates.
8. **Verify/accept:** stop VM3 and show inference continues with buffered events; recover and reconcile events. Stop VM2 and show VM3 reports the outage. Rehearse rollback, per-host reboot/startup and off-host restoration before registration/final demonstration.

### 2.4 Two-VM setup sequence

1. **VM1 tracking/training/staging:** deploy the same services and trusted runners as three-VM steps 1–3. Preserve actual staging and reserved resources; do not move training onto production.
2. **VM2 production first:** install inference/proxy, deployment agent, release records and durable event spool. Benchmark peak batch/concurrency use and rollout headroom before adding monitoring.
3. **VM2 monitoring separately:** create a distinct Compose project for ingestion/event-label storage, Prometheus/Grafana/Alertmanager and report jobs. Keep different volumes, credentials, networks and restart lifecycle from inference; explicitly connect only the necessary private service paths.
4. **Local reliable forwarding:** send spooled events to the local monitoring ingestion service using the same acknowledgement/retry/deduplication contract. A monitoring-container restart must not stop inference or invalidate original predictions.
5. **Resource protection:** cap reports/scrape retention/cardinality; run heavy analytics off-peak and reserve disk for events. If bounded reports still violate API targets, run heavy offline analysis on VM1 using a controlled snapshot while keeping monitoring collection on VM2. This is a measured exception with recorded access and data versions.
6. **Independent probe on VM1:** check VM2 through the actual service route and retain outage evidence outside VM2. Use an authorized notification path independent of VM2; a stopped VM2 cannot run its own alert stack. Reserve enough VM1 resources for the probe.
7. **Wire identical release stages:** hosted CI → VM1 delivery → VM1 staging → VM2 rollout. Configure monitoring targets to VM2 and the VM1 probe without changing model selection, manifest or API contracts.
8. **Off-host backups:** copy consistent monitoring/event/label state outside VM2, alongside the existing MLflow/artifact backups. A copy on VM1 is a separate-host safeguard; institutional backup storage is preferable where available.
9. **Verify/accept:** stop only monitoring containers and prove inference/buffering continue; run reports alongside representative scoring and check latency/memory. Stop VM2 and show the VM1 probe detects failure. Restore VM2 production/monitoring state, reconcile records and document any lost interval. Exercise rollback and reboot persistence.

### 2.5 Profile configuration and migration

Plan two versioned environment profiles under `infra/` with a shared release/deployment contract. Profile settings include VM addresses, runner routing, staging/production endpoints, tracking URI, monitoring/ingestion destination, scrape targets, retention/resource budgets, backup destination and external probe location. Keep secrets separate. Record the profile/config hash in deployment evidence; it is infrastructure identity, not a reason to retrain the model. Validate runner availability and network routes before enabling a profile; labels alone do not provision or secure runners.

Moving from two to three VMs: provision VM3, restore a consistent monitoring/event-store snapshot, change forwarding at a recorded cutoff, replay pending events with unchanged IDs and reconcile counts before retiring VM2's old monitoring store. Preserve the production endpoint and predictor digest. In the reverse direction, first prove VM2 capacity, restore the store locally, switch/reconcile forwarding and enable VM1 probing before retiring VM3. Preserve read-only old state until reconciliation succeeds; avoid split-brain writes and do not promise zero telemetry gaps without testing migration behavior.

Install Git on developer machines and VM1 for controlled checkouts; use GitHub online as the shared source/workflow host. Do not host a replacement Git platform on a VM. The production runner may need Git for workflow checkout, but production inference itself consumes images/configuration, not an editable source tree.

## 3. Map tutorial files to planned responsibilities

| Tutorial file/component | Planned change |
| --- | --- |
| `1_continuous_integration.yml` | Separate unprivileged PR checks from trusted publication; frozen dependencies; tests of actual project functions |
| `2_continuous_delivery.yml` | Exact-source checkout, versioned BTS inputs, temporal training/search, quality gates, candidate registration and package |
| `3_continuous_staging.yml` | Deploy pinned candidate on VM1; required readiness/contract/parity/load/monitoring checks |
| `4_continuous_deployment.yml` | Deploy the exact staged release to VM2; verify actual endpoint; record success or rollback |
| `training/train_model.py` | Thin entry point calling shared ingestion/features/training/evaluation modules |
| `serving/app.py` | Actual raw-record `/classify` contract and complete predictor loading; proposed FastAPI replacement |
| `model-promotion/promote_model.py` | Validate release/version identity and transition evidence; prevent premature moving-alias promotion |
| `deploy/deploy.sh` | Replace hard-coded foreground deployment with a pinned, repeatable VM rollout operation |
| `tests/` | Actual business-rule, leakage, API, parity, release and monitoring tests |
| Dependency/Docker files | One authoritative lock strategy, training/serving dependency groups and tested compatible runtime |

Plan shared Python package responsibilities under `src/flight_delay/`, with `configs/`, `infra/`, `docs/`, `tests/` and versioned selected EDA notebooks. Keep wrappers simple: reusable behavior belongs in importable/testable modules. Preserve tutorial attribution and clarify its reuse expectations before broadly redistributing copied material; no license file was present in the reviewed tree.

## 4. Fix baseline weaknesses before trusting the chain

1. Carry originating source/release identity explicitly; default `github.sha` and checkout under `workflow_run` can describe a different default-branch state.
2. Support automatic and manual events deliberately; the tutorial's success-only `workflow_run` condition skips its manually dispatched downstream jobs.
3. Fail required E2E checks when the service is unavailable; never skip an entire deployment gate.
4. Register candidates without assigning staging/production aliases before validation.
5. Use immutable digests/versions; moving image tags and model aliases must not independently select runtime assets.
6. Deploy onto persistent VM infrastructure; a hosted-runner container is not an evaluation endpoint.
7. Restrict job permissions, publication and internal runners to trusted events.
8. Correct test discovery, placeholder tests, actual-module coverage and sequential tests mislabeled as concurrency tests.

Record each correction as an issue/PR with a failure example and verification. This supplies independent engineering evidence beyond the tutorial baseline.

## 5. Identity, manifests and release state

**Code SHA alone is not a release ID.** The same source can be trained on different data/configurations or with different seeds. Use a unique release identifier incorporating a run identity, with source SHA retained as lineage.

Every candidate has a manifest containing:

| Identity group | Required values |
| --- | --- |
| Source | Repository, original source SHA, originating CI run/attempt, trusted event/branch |
| Data | Source/prepared data manifest hashes, training/validation date cutoffs, eligibility version |
| Procedure | Feature/schema/config hashes, lock/runtime identity, seed/thread settings, decision-policy version |
| Training | Training-image digest, MLflow experiment/run ID, exact registered version |
| Predictor | Artifact checksums, preprocessing/lookup versions, class/probability-column mapping |
| Serving | Final inference-image digest, compatible platform, API schema version |
| Gates | Evaluation report/gate-policy hashes, pass/fail results, staging evidence |
| Deployment | Target, previous release, actual deployed digest/version, timestamps and health result |

Produce immutable phase-specific records that reference the previous record's checksum. Do not overwrite an earlier manifest to conceal transitions. Store them as workflow artifacts and in persistent release storage; retain independently of temporary runner disks and artifact expiry.

Lifecycle: **built → trained candidate → qualified → staging validated → deployment pending → deployed**, or a recorded **rejected/failed/rolled back** state. Registration is not promotion. Registry aliases such as `candidate`/`staging`/`production` aid visibility, but runtime uses exact versions/digests. Record production alias updates after a healthy rollout; if an alias update fails, reconcile it against actual deployed state instead of pretending the rollout did not happen.

## 6. Workflow chaining and admission rules

Retain the four separate tutorial workflows initially. CI on a trusted main update can trigger delivery, then staging, then deployment. This uses three `workflow_run` handoffs; monitoring/CT should be independently triggered rather than extending that event chain indefinitely. GitHub limits chained levels; see [workflow_run documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run).

At the first handoff, verify the upstream workflow's successful conclusion, event type, repository and trusted branch, and resolve its tested source SHA from the upstream payload/artifact. Check out that explicit source for data/model commands. Pass the original manifest through subsequent workflow runs; an immediate predecessor's context SHA is not a substitute for the originating identity. Fetch artifacts using the exact upstream run ID, validate provenance/checksums, and never search for the latest similarly named artifact.

PR workflows may validate arbitrary contributions but do not authorize delivery or VM access. Main push/manual trusted release paths are distinct. Validate the dispatcher and supplied release/source inputs for manual runs; rerunning a stage is permitted only when its prerequisites and immutable artifacts exist. A manual deployment must not implicitly choose today's `production` tag.

Use separate concurrency controls for candidate training and deployments. Training can be queued to respect VM1 capacity. Serialize production mutations through completion/rollback; do not abruptly cancel a running production rollout. Mark superseded candidates explicitly instead of racing mutable aliases. Use unique temporary container names/ports and always-run cleanup on persistent runners.

If this bookkeeping becomes unwieldy, a single orchestrator with reusable stage workflows is an acceptable later refactor. It must preserve four stage responsibilities, explicit artifact handoffs and reviewable evidence; do not change topology merely to match YAML file count.

## 7. Workflow 1 — Continuous integration

**Triggers:** PRs, relevant pushes to main, manual validation. **Runtime:** hosted runner. **Inputs:** source/ref and pinned small fixtures. **Output:** test/build evidence, plus immutable training/serving-base images only for trusted publication.

Step sequence:

1. Check out the event's intended source and record SHA/ref/event.
2. Install the chosen compatible Python/uv versions and perform frozen dependency synchronization. Choose a tested runtime; the tutorial uses Python 3.13 whereas the overall plan tentatively uses 3.12. Resolve this once and apply it consistently.
3. Validate configuration schemas, feature allowlist and lockfile; run Ruff and targeted type checks.
4. Run deterministic target/eligibility/time/category tests and tests of actual feature/training functions.
5. Run API tests with injected local test predictors. Do not import an app that attempts remote MLflow access during unit-test collection.
6. Execute a small complete training/serialization/offline/API parity path. Verify count/order, duplicate records, batch independence and forbidden-field exclusion.
7. Build training and serving-base images; run container checks. Scan dependencies/images and apply the documented vulnerability policy.
8. For trusted main publication only, authenticate with scoped package-write permission, push images and capture digests. PR jobs build without publishing or deployment credentials.
9. Emit CI manifest and test reports, including executed/skipped counts and failing checks.

Use maintained checkout/setup/cache/artifact and Docker build/login actions, verifying and pinning releases when implementation begins. Cache dependencies/content-addressed data, not unversioned model outputs. Documentation-only changes still receive relevant checks but should not force expensive full model training; explicitly route inference/config changes through sufficient release checks.

**Failure rule:** no downstream candidate training/publication authorization from failed or untrusted CI. **Acceptance:** small pipeline succeeds without private network access and checks source/data/model/API compatibility meaningfully.

## 8. Workflow 2 — Continuous delivery and candidate selection

**Trigger:** successful trusted CI for a training-relevant change, authorized manual training, or approved versioned data update. **Runtime:** VM1 training runner. **Inputs:** exact CI identity/images, immutable data/configuration. **Output:** qualified registered candidate, final serving-image digest and evaluation evidence.

Step sequence:

1. Validate upstream provenance and pull the training image by digest. Use read-only dataset inputs and bounded resources; do not copy host credentials into images.
2. Validate data manifests/checksums, required months/schema, eligibility counts and chronological split specification. Stop on invalid data before fitting.
3. Construct target from valid `ARR_DELAY`; construct `X` through the pre-scheduled-departure allowlist. Keep outcome/eligibility columns outside all predictor transforms.
4. Run selected feature configurations with fold-contained imputation/scaling/encoding/selection/PCA/LDA where applicable. Exploration produces versioned decisions; automation consumes those configurations instead of silently inventing new feature policies.
5. Fit dummy/logistic baselines and the bounded main challenger on the chronological development folds. Track all configurations, including failures, in MLflow.
6. Apply the declared selection protocol below. Freeze algorithm/features/hyperparameters/decision policy before the protected final evaluation.
7. Log all data/split/config/runtime lineage, metrics, plots, resource measures and predictor artifacts. Register the selected candidate as an exact version without environment promotion.
8. Run explicit quality/compatibility gates. Registration may retain a rejected model for audit; it must remain marked rejected and undeployable.
9. Build the final serving release with that complete predictor embedded, or package a pinned/checksummed deployment artifact if size justifies it. The CI serving-base image is not already the final trained release. Capture the final digest; test serialization and a local batch through the final image.
10. Emit the qualified candidate manifest for staging. Preserve a rejection report if any gate fails.

### Search, validation and selection protocol

Use the overall plan's expanding chronological folds through September 2023, with October–December 2023 protected initially. Grid/random/Optuna searches all evaluate each candidate across the same development folds, refitting learned preprocessing within every fold. Early stopping/calibration use earlier development partitions, never the final holdout. Begin with small grids/budgets; large exhaustive combinations are not automatically better engineering.

| Model | Parameters to investigate | Search approach |
| --- | --- | --- |
| Logistic regression | Regularization C, class weighting, legal feature variant | Small logarithmic C grid and a few preprocessing alternatives |
| LightGBM multiclass | Leaves/depth, learning rate/iterations, minimum leaf size, regularization, sampling, class/sample weights | Initially 15–30 bounded trials, adjusted after VM benchmarking |
| Optional challenger | A small justified CatBoost or XGBoost parameter set | Add only after baseline delivery is reliable |

Exact ranges are versioned experiment choices established from small pilots, not hard-coded universal recommendations. Evaluate unweighted and moderately weighted training; preserve natural evaluation class proportions. Do not use binary imbalance settings blindly for multiclass prediction.

Selection order:

1. Discard illegal/incompatible/resource-exceeding candidates.
2. Rank by mean development-fold macro-F1, showing each fold rather than only the mean.
3. Apply versioned severe-class and sufficiently supported subgroup regression constraints on comparable records.
4. Inspect macro/per-class ROC-AUC, severe AP, log loss and confusion matrices as complementary evidence. Compute ROC/PR from internal held-out probabilities with fixed class ordering.
5. For practically close candidates, use temporal uncertainty and a documented tolerance; prefer lower inference cost, smaller artifacts and simpler preprocessing. Define the tolerance before reviewing final candidate rankings and use a deterministic final tie-break if still equal.

The final holdout is a one-time assessment of a frozen modeling procedure, not a repeated automated tuning gate for every commit. Ordinary delivery iterations use development windows plus operational gates. Version the evaluation protocol, disclose any exhausted holdout, and identify prospective centralized rounds separately. If refitting on all 2022–2023, distinguish that deployment model from the earlier held-out model; report no fictitious independent 2023 test for the refit.

**Acceptance:** candidate beats/appropriately improves upon reference behavior under the declared policy, carries full lineage, and is deployable as a complete raw-record predictor. Numerical thresholds must be justified with flight data; never copy Iris's 0.85/0.90 accuracy targets.

## 9. Workflow 3 — Continuous staging

**Trigger:** qualified candidate manifest. **Runtime/target:** VM1 staging. **Output:** staging validation record tied to the exact serving/predictor identity.

1. Verify candidate qualification and pull the exact final serving digest.
2. Deploy into a separate staging Compose project with staging credentials, event stream and private endpoint. Production data must not be mixed with staging tests.
3. Wait with bounded polling for complete model readiness. Stop with failure on timeout; do not skip tests or reload a moving alias to make the gate pass.
4. Verify loaded release/model identity matches the manifest.
5. Exercise exact `/classify` behavior: single/multiple/duplicate inputs, order/count, known class strings, unknown categories, missing optional fields and malformed required fields.
6. Compare offline and API predictions on a pinned representative sample; test batch permutation and chunking invariance.
7. Run actual parallel-request and realistic batch/load tests within resource limits. Avoid heavy concurrent VM1 training; record hardware context, and recognize that VM2 capacity still needs production checks.
8. Verify prediction events carry source release identity, persist and reach the monitoring store, with staging namespace and idempotent replay.
9. Exercise a failed artifact/readiness scenario, and confirm previous staging state can be restored.
10. Emit successful evidence and mark the exact candidate staging-validated. Update the staging alias only for the successfully validated version. Queue that release for deployment rather than marking it already deployed production.

**Failure rule:** keep production unchanged, preserve diagnosis and reject deployment eligibility. **Acceptance:** actual deployed staging behaves correctly; all mandatory tests executed and gates passed for the exact candidate.

## 10. Workflow 4 — Continuous deployment

**Trigger:** trusted staging-validation record or authorized redeployment of an already qualified release. **Runtime/target:** VM2. **Output:** actual deployment record or failed-rollout/rollback evidence.

1. Acquire production deployment lock/concurrency slot; validate provenance and exact staging manifest.
2. Record current release, proxy route and artifact identities as rollback baseline. Check disk/RAM/headroom and event-buffer state.
3. Pull the staged image by digest. Do not rebuild, retrain or resolve moving model aliases for production.
4. Start a replacement container on a private alternate port if capacity supports blue/green. Otherwise use the documented controlled-restart procedure and downtime budget.
5. Verify readiness, actual loaded identity and contract smoke tests against the candidate before changing traffic.
6. Switch the proxy to the validated replacement. Confirm the real evaluator-facing route, response contract, error/latency/resource behavior and event recording.
7. On failure, restore the previous release/proxy route, verify recovery, mark failed candidate and retain logs. Rollback must restore the image/model/schema/decision-policy combination together. Keep prediction store migrations compatible with both releases or plan their recovery explicitly.
8. On success, record actual deployed state, update registry presentation aliases and retain the previous artifact for rollback. A green runner job alone is not the production record.
9. Verify restart/reboot persistence, publish a concise workflow summary and release evidence, and remove only temporary resources after the observation window.

After first successful rollout, complete endpoint registration and store confirmation. Future releases preserve the external endpoint unless a coordinated contract change is required. Operational smoke checks cannot establish predictive quality; delayed labeled evidence may later justify a separate controlled rollback.

**Acceptance:** persistent service on VM2 is reachable through the agreed route, exact staged assets are loaded, monitoring observes it and the previous release is recoverable.

## 11. Permissions, environments and secrets

Use read-only permissions by default and package-write permission only in trusted image-publication jobs. Keep PR/fork jobs away from internal runners and deployment secrets. Never copy the tutorial's `write-all` policy wholesale. A Docker-capable self-hosted runner can be host-privileged; restrict its trusted workflow access and isolate it according to DEI's capabilities.

Plan distinct training/staging/production environment scopes, runner labels and concurrency groups. Labels route work but are not a security boundary by themselves; repository/workflow admission and credentials supply the boundary. If required approval/protection features are unavailable under the repository plan, document and implement equivalent trusted branch/workflow controls.

Nonsecret configuration includes registry host, tracking endpoint, experiment/model names and topology addresses. Secrets include MLflow credentials, read/write registry credentials, SSH/deploy identity where used, event-ingestion credentials and database passwords. VM production image pulls should use a dedicated appropriately scoped credential; do not assume a workflow's temporary token is a permanent host credential.

Record pinned action/tool versions, expiry/rotation procedures and approved firewall routes. Remove public unauthenticated model-reload operations; administrative changes must follow the versioned deployment path or a restricted audited operation.

## 12. Quality-gate policy and tests

| Gate | Required evidence | Failure handling |
| --- | --- | --- |
| Data | Schema/checksums, eligibility counts, date boundaries and target validity | Stop before training |
| Leakage | Explicit allowlist, train-only fitted state, point-in-time aggregate checks | Reject procedure |
| Modeling | Fold/class/subgroup metrics, reference comparison, fixed selection rules | Register as rejected or retain runs only |
| Artifact | Complete predictor, signatures, class mapping, load/parity and checksums | Reject release |
| Contract | Raw BTS envelope/output strings/count/order, unknown/malformed policy | Fail staging |
| Resource | Measured batch/concurrency latency/memory and rollout headroom | Revise limits/candidate or deployment strategy |
| Observability | Durable event identities, scrape health, delivery/replay and report compatibility | Fail initial release readiness; explicitly assess later degradation |
| Rollout | Healthy real route and recorded actual identity | Restore previous release |

Required tests must fail rather than skip on unavailable dependencies in their designated environment. Unit tests mock remote boundaries; integration tests deliberately validate them. Fix test discovery to `tests/`, remove placeholders, use actual shared functions and assert specific client-error semantics rather than accepting an internal server error.

Include malicious/outcome field injection, target boundary values, invalid scheduled times, absent classes in metric windows, unknown categories, release mismatches, missing artifacts, service timeout, failed handoff, deployment race, monitoring outage and rollback. Model-quality gates are statistical checks with support/uncertainty, distinct from deterministic unit tests.

## 13. Monitoring workflows and optional CT

Monitoring does not form a fifth deployment-chain level. Run scheduled local jobs or a separate trusted workflow on VM3; use VM2 placement in fallback. Scrape service/host metrics and process persisted production prediction events. Prediction forwarding uses a local durable VM2 spool, authenticated ingestion, acknowledgement/retry and central deduplication. Monitoring interruptions should not block inference while buffer capacity remains available.

Without labels, report missingness, unknown categories, feature/prediction distribution drift and service health. With released labels, join original events idempotently and report overall/per-class/airline/origin-airport performance, ROC/PR where supports permit, label coverage and uncertainty. Alert using practical effects, support, persistence and seasonal references; input drift alone is not proof of model deterioration.

CT, if implemented, receives a deduplicated approved trigger, checks allowed new-label availability and invokes the same delivery/selection/staging/deployment path with a new release ID. It must not overwrite production on detecting drift. Compare champion and challenger on the same later eligible window excluded from candidate training; follow cooldowns and immutable lineage. DVC can manage data snapshots/stage dependencies while MLflow remains the model/experiment registry.

## 14. Implementation increments and milestone evidence

| Increment | Work | Completion proof |
| --- | --- | --- |
| 1: baseline corrections | Identity/admission, strict E2E failure, candidate-only registration, test discovery and permissions | Tests of failure paths plus clean tutorial-style sample chain |
| 2: flight sample CI | Shared modules, legal fields/labels, small temporal fixtures and `/classify` | Passing deterministic data/model/API parity checks |
| 3: tracked delivery | Full BTS data, bounded search/folds, MLflow lineage and complete release packaging | Reproduced candidate and declared selection report |
| 4: actual staging/production | VM runners, pinned manifests/digests, real gates, rollout/rollback and registration | Persistent registered endpoint and exact-release evidence |
| 5: monitoring | Event buffering/joining, drift/subgroup dashboards and alerts | Delayed-label and subgroup-degradation demonstrations |
| 6: optional extensions | DVC reproduction, gated CT | Clean-checkout reproduction and audited trigger-to-release chain |

By **10 November 2026**, complete increments 1–4 and persist predictions from the first evaluator release. By **11 December 2026**, complete monitoring, recovery drills, report and assessments; add bonuses only when the core system is stable. Use the overall plan's weekly schedule and record blockers early, particularly VM/network access.

For each stage, keep source PRs, workflow run links, image digests, manifest hashes, MLflow run/version links, test/quality reports and rollout/monitoring evidence. Document rejected candidates and actual tradeoffs. Every member should be able to trace one flight from raw legal inputs through preprocessing, model selection, prediction, delayed label and subgroup evaluation.

## 15. Final acceptance and recommended starting task

The CI/CD system is complete when a trusted source/data change can train and evaluate reproducibly, produce a qualified complete predictor, validate it on real staging, deploy that exact release persistently and recover safely; when events survive ordinary monitoring interruptions and later labels measure the original predictions; and when all transitions are traceable without undocumented manual copies.

The selected infrastructure profile must also pass its Section 2 acceptance checks. For `three_vm`, demonstrate monitoring remains operational during a VM2 outage and queued events survive a VM3 interruption. For `two_vm`, demonstrate monitoring-container isolation, measured shared-host resource limits, independent VM1 outage detection and off-host recovery. Implement and validate the available profile; maintaining both documented paths does not require operating five VMs or duplicating production environments.

Start implementation with **increment 1 plus the immutable release-manifest contract**. Then introduce a small flight fixture and the actual API. This makes later full training and VM rollout evidence trustworthy while retaining the professor's recognizable four-stage architecture.

Source anchors: [tutorial workflows](https://github.com/joaoplay/laia-tutorial/tree/5649bc3c69728c98195227b977a36b80ab232660/.github/workflows), [training script](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/training/train_model.py), [serving application](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/serving/app.py), [E2E tests](https://github.com/joaoplay/laia-tutorial/blob/5649bc3c69728c98195227b977a36b80ab232660/tests/test_e2e.py), [GitHub workflow events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run).
