# Monitoring architecture, integration contract and acceptance

The monitoring implementation and deployment design cover collection, durable transport, delayed-label evaluation, dashboards and alert delivery. Integration follows the [implemented CI/CD architecture](../cicd/2_CICD_SUMMARY.md) and the [flight input contract](../feature-engineering/2_FEATURE_CONTRACT.md). The earlier [CI/CD monitoring/CT plan](../cicd/0_implementation_plan_cicd.md#13-monitoring-workflows-and-optional-ct) is design history, not an implemented retraining controller. Deployment configuration and local integration tests provide implementation evidence; they do not establish that any VM has been configured or that production traffic has been observed.

The [local operator guide](1_LOCAL_MONITORING.md) describes prediction correlation, label imports and reproducible reports. The checklist below separates code/configuration checks from actual infrastructure acceptance.

**Current documentation reconciliation: 11 December 2026, `final-steps` at
`264dc08`.** The checked-out source
uses **ledger schema v4**. Monitoring work is attributed to Bruno Su Du
(`BrunoSuDu`), PRs #24/#31/#36/#38/#39, in the
[supplied work summary](6_MONITORING_WORK_SUMMARY_PT.md).
The [6 November commissioning](4_VM_VALIDATION_2026-11-06.md) records the
earlier v3 installation; the summary adds the November 24–25 v4 cutover and
November 30 IP recovery. These are dated operational records, not new VM checks.
Earlier seven-day model/five-minute service-window descriptions are superseded
by the mode-specific defaults below.

This is the mixed-feature frozen-release branch, not the operational-cascade
branch. Carryover memory about later Q4 history seeds, operational serving or
workflow disabling is not proof of implementation or live state here.
No VM was accessed, monitoring stack started, model loaded or request sent
for this audit.

## Components and trust boundaries

```mermaid
flowchart LR
    Client[Prediction client] --> API[VM2: flight API]
    API --> Spool[(VM2: durable prediction spool)]
    Spool --> Shipper[Bounded retrying shipper]
    Shipper -->|Authenticated ingestion| Central[(VM3: central event and label ledger)]
    Client -->|POST /labels: mode and request ID| API
    Labels[Released ground truth] --> Import[Protected local label CLI]
    Import --> Central
    Central --> Reports[Windowed reports and metrics]
    Reports --> Prom[Prometheus]
    Hosts[Optional host exporters: not commissioned] -.-> Prom
    Probe[Independent API probe] --> Prom
    Prom --> Grafana[Grafana dashboards]
    Prom --> AM[Alertmanager]
    AM --> Receiver[Approved notification receiver]
```

The recommended three-VM placement keeps training/staging on VM1, serving and its local spool on VM2, and central monitoring on VM3. The current staging workflow remains independent and does not send events to the production ledger; any staging monitoring must use separate storage, credentials and evaluated data. A two-VM installation may place central monitoring on VM2 in a separate project, but still needs an independent VM1 probe and off-host backup. Co-location preserves functionality; it does not provide availability isolation from VM2 failure.

| Component | Responsibility | Writes |
| --- | --- | --- |
| Flight API | Validate, predict, durably record before success | Local spool |
| Shipper | Send bounded batches; retry unacknowledged events | Local delivery checkpoint |
| Central ingestion | Authenticate, validate and deduplicate complete batches | Central ledger |
| Label importer | Join released labels to original predictions | Central label table |
| Report engine | Compute current/reference windows without training | Read-only ledger access |
| Prometheus/Grafana | Collect and visualize bounded monitoring series | Separate monitoring volumes |
| Alertmanager | Group and route alerts to an approved receiver | Alert state |
| Independent probe | Observe the evaluator-facing serving route | Probe metrics |

## Prediction and identity contract

The public `/classify` retains the ordered assignment response, with up to
2,000 rows/8 MiB. It accepts optional external `request_id` and `mode`
(`live`/`sandbox`, default `manual`). Invalid input rows receive `on_time`
fallback rather than rejecting the entire batch; fallback status and usable
airline/origin metadata remain observable. Transport retains original
internal request/prediction identities; the external callback correlation is
`mode` + `request_id` + zero-based position. Repeated flights/attempts remain
separate observations; retries of the same transport event do not duplicate it.

Events retain observation time, request status/latency, model-artifact SHA-256, configuration hash, and ordered predictions with canonical pre-departure fields. When provided, the scheduled-flight identity is retained separately as metadata: date, reporting carrier, flight number, origin, destination and scheduled departure clock. Flight number aliases and zero-padding normalize to a canonical nominal identifier. It is not added to model features or the model configuration. Identity metadata never changes the classification outcome: an invalid, incomplete or ambiguous identity is stored as unknown (null) and the prediction succeeds unchanged. Arrival outcomes, unused payload fields, credentials and traceback text do not become predictor-feature events. True classifications and their availability times are stored separately. Model/configuration identity must remain unchanged when events are forwarded or labels arrive.

Use original request/prediction IDs throughout forwarding. Never create replacement IDs on retry. Outcome matching uses the full six-field scheduled-flight identity rather than flight number alone or a date/carrier/route guess. A physical flight's outcome intentionally labels all of its recorded predictions made before the outcome became available, across requests/models unless an operator filters a model version. No closest-time/first-row match is permitted. Malformed identities and conflicting outcomes reject the complete import. Outcomes for flights with no prior prediction are skipped and reported as `unmatched_flights` (an optional strict mode rejects them instead), and cancelled/diverted outcomes are skipped and reported as `ineligible_rows`, so a raw release file need not be pre-filtered. Repeated labels, including a later republication of the same class, are idempotent and keep the first recorded availability. Records without a flight number keep the legacy prediction-ID path. The common BTS CSV/JSONL adapter is implemented, but its fields and identity coverage must still be checked against the evaluator's actual release format. Keep production and synthetic/staging stores separate so demonstration results cannot appear as production model performance.

## Durable forwarding and failure behavior

The current store accepts **SQLite schema v4 or empty storage**, not an
automatic in-place v3 upgrade. Predictions without a valid flight identity
keep a null identity. Events can retain aligned flight-identity metadata.
The historical cutover used coordinated writer shutdown, verified v3 backups
and v4 reinitialization, central receiver first. Keep the matching old image
and database backup for manual restoration; a backup count is not evidence
that old records were migrated into the fresh v4 ledger. See the
[historical cutover checklist](5_V4_CUTOVER_CHECKLIST.md) and
[current operator safeguards](1_LOCAL_MONITORING.md#reinitialize-test-ledgers-for-v4).

The API commits its local request and prediction transaction before acknowledging a monitored prediction. If that local persistence fails, it returns a structured `503 monitoring_unavailable`; it does not falsely promise a recorded result. A remote monitoring outage has a different outcome: local writes continue while buffer capacity remains, and forwarding retries later.

The transport contract requires:

1. Read a bounded, stable batch from the durable spool without deleting it.
2. Authenticate to the configured central endpoint; use TLS for traffic leaving a trusted local/private development boundary.
3. Validate the complete batch and commit its records atomically at the receiver.
4. Return a durable acknowledgement tied to the submitted batch/identities.
5. Advance the local delivery checkpoint only after verifying that acknowledgement.

Delivery is at least once. Exact retries must not increase request/prediction counts; conflicting reuse of an identity rejects the batch instead of rewriting original evidence. Timeouts, receiver errors or a lost response preserve the batch for retry. Retry/backoff and process restart must retain the same identities. An invalid or permanently rejected event needs visible operator attention rather than silent deletion or endless unreported retry.

A persistent checkpoint is separate from the event record. v4 sends requests
before their label events and maintains independent ACK-gated cursors for
both streams. Default ledger retention is 30 days for live/manual and 24 hours
for sandbox; producer cleanup waits for request and label acknowledgements.
Acknowledgement is not itself a retention policy. Monitor queue size/oldest
pending age and storage capacity; do not delete pending data to make a queue
appear healthy. Disk-pressure/load/whole-VM recovery acceptance remains open.

## Ingestion and endpoint protection

Central writes require a configured ingestion token. Ingestion and read tokens are distinct and require at least 24 visible ASCII characters. Supply them through `--ingest-token-file` / `--read-token-file` or `MONITORING_INGEST_TOKEN` / `MONITORING_READ_TOKEN`; do not put actual values in Compose files, dashboards, examples, Git history or logs. Missing/invalid credentials reject the request, and missing/equal/invalid token configuration prevents central startup.

`GET /healthz` exposes minimal readiness only. `GET /report` and `/metrics` require the read Bearer token or browser Basic username `monitor` with the read token as password. `POST /ingest` accepts only the ingestion Bearer token. Loopback-only defaults support local inspection. Container listeners may bind internally to all interfaces, while host publication remains loopback/private behind the selected proxy/firewall. Cross-VM deployments must explicitly configure TLS, routable addresses and access rules; Compose service names do not resolve across hosts.

**VM2 exposes `/labels` for the leaderboard callback; VM3 does not expose a
public general-purpose label-import route.** Valid live/sandbox callbacks
match external request ID and ordered position, store outcomes separately,
and return HTTP 200 with inserted/duplicate/conflict/unmatched/invalid counts.
The first receipt sets availability; repeated matching callbacks are idempotent.
Missing/unusable callback structure returns 400; storage failure returns 503.
The v4 shipper forwards these label events after their requests.

The protected local CLI remains the separate BTS CSV/JSONL/full-flight-identity
or internal-prediction-ID import route, preferably against the central
evaluated ledger. Same-class repeats preserve first availability; conflicting
imports reject atomically. If labels precede centrally available predictions,
retain and retry the original release file after reconciliation. See
[callback versus CLI semantics](1_LOCAL_MONITORING.md#receive-leaderboard-labels);
their error/count handling is not interchangeable.

The notification receiver is a separate trust boundary. Local tests may use a disposable webhook sink with no external side effect. Configure any real email, chat or external webhook only through the team's explicitly approved notification destination and credentials.

## Metrics, drift and label availability

Windows use request observation time and `[start,end)` boundaries. An
`as_of` cutoff hides labels released later, even if physically stored.
Current defaults:

| Mode | Model window | Service window | Retention |
| --- | --- | --- | --- |
| live | 3 days | 6 hours | 30 days |
| manual | 3 days | 6 hours | 30 days |
| sandbox | 1 hour | 1 hour | 24 hours |

Explicit boundaries also define service boundaries for replay. The deployed
Compose configuration uses `--baseline-previous-window`: the immediately
preceding equal-size window **of the same mode**, not training data.
Explicit references must be earlier/disjoint. Compare matching model/config
identities and keep sandbox separate from live. Reports expose label-delay
`p50`/`p95`; default refresh is 60 seconds, distinct from window/retention length.

Service metrics cover request counts, 4xx/5xx error rates and latency. Report p50/p95 with an explicit quantile convention; a precomputed per-window percentile is not an aggregatable histogram across instances. These quantities are Prometheus gauges, not monotonic counters. App latency covers work through prediction and excludes the SQLite commit, proxy/network transmission and response delivery; the independent probe measures HTTP round-trip health. Host CPU, memory and disk use come from the optional Linux node-exporter profiles, not prediction events.

Performance reports cover label coverage/pending counts, accuracy,
fixed-three-class macro-F1, confusion matrix and severe recall, by mode,
overall and by airline/origin. No labels means `awaiting_labels`/null metrics;
no true severe cases means undefined severe recall. `insufficient_support`
groups remain visible but suppress corresponding alerts. Current illustrative
thresholds require 30 labelled predictions, 5 severe examples for severe recall,
and 5 requests for service support. Mature-label coverage uses a **one-day**
grace (`expected_label_delay_seconds=86400`) and threshold 0.8. Calibrate these
values against the permitted development data and actual release schedule.

Categorical input differences and prediction-distribution differences use total variation distance; numeric differences use empirical-CDF maximum distance. Reports expose categories new to the selected baseline, which does not prove those categories were absent from the model's training vocabulary. These are descriptive effect scores, not statistical significance tests or proof that model quality deteriorated. Scheduled HHMM is an ordered clock representation with a midnight boundary, so near-midnight changes require domain interpretation. Reference seasonality, sample dependence and label-coverage differences must be reviewed before treating a score as an operational incident.

Threshold configuration is versioned independently from the predictor. Initial values are illustrative until calibrated with development evidence. Distinguish input-drift alerts, low current performance, matched-reference performance drops, subgroup-only deterioration, service failure and telemetry freshness failure. Apply sample support and an alert persistence window; one unusual small batch should not establish a trend. Suppression must be visible so absence of alerts cannot be mistaken for proof of good performance.

Avoid prediction IDs, request IDs and timestamps as Prometheus labels. Bound group/version series by the retention and support policy. Use detailed event/report views for individual observations. Never include ingestion tokens, feature values containing uncontrolled text or raw HTTP bodies in metric labels.

## Dashboard and alert expectations

The operational dashboard should expose: service availability and latency/error rates; observed requests/predictions; spool delivery/freshness; current model/configuration identity; label coverage/pending counts; overall/per-class/airline/origin performance; drift scores/reference windows; active alerts and insufficient-support states. Display empty/unknown states explicitly rather than drawing zero-valued performance.

The v4 dashboard has a mode selector. The source defines **13 Prometheus
rules**, nine non-host and four host rules. With
[`targets/nodes.json`](../../deploy/monitoring/targets/nodes.json) empty and
no installed node exporters reported, the four host conditions are not
operationally covered; this is not evidence of healthy CPU/memory/disk.
Nine applicable rules do not mean nine currently firing alerts.
They cover independent endpoint checks, exporter/freshness failures,
supported live report alerts, fallback above 20% for 15 minutes (live/sandbox),
backlog and shipping delay. Notification delivery currently ends at the
private receiver; no email/chat destination is configured.

Grafana is a visualization client; provisioning it does not establish that the metrics, labels or alert routing are correct. Prometheus rules should express the agreed duration/support requirements, and Alertmanager should group/deduplicate before routing to the configured receiver. A successful alert rule evaluation is separate from demonstrated notification delivery.

### Checked-out Prometheus/Grafana configuration

| Source | Effective configuration / integration |
| --- | --- |
| `deploy/monitoring/compose.yaml` | Prometheus `v3.5.0`, Grafana `12.2.0`, Alertmanager `v0.28.1`, blackbox `v0.27.0`; separate persistent volumes. Host publications default to loopback (monitoring 8002, Prometheus 9090, Alertmanager 9093, Grafana 3000). |
| `prometheus/prometheus.yml` | 15-second scrape/evaluation; central reports and producer metrics use the read-token file; self/exporter scrapes, file-discovered probes/producers/nodes; Prometheus stores 15 days, independently of ledger retention. |
| `compose.vm.yaml` + `prometheus/prometheus.vm.yml` | Explicit VM3 overlay, not combined with the local overlay: installed immutable monitoring image, HTTPS producer scrape and HTTPS blackbox module, mounted CA and production discovery files. |
| `grafana/provisioning/datasources/prometheus.yml` | Read-only provisioned datasource UID `laia-prometheus`, internal `http://prometheus:9090`; Grafana does not directly query SQLite, MLflow or DVC. |
| `grafana/provisioning/dashboards/laia.yml` | File-provisioned noneditable dashboard in `LAIA monitoring`; JSON is `grafana/dashboards/flight-monitoring.json`. Authentication is required; anonymous access/sign-up disabled. |
| `alertmanager/alertmanager.yml` | Only `local-evidence` receiver, authenticated internal `notification-sink:8003/alerts`; group wait 10 seconds, interval 1 minute, repeat 3 hours; resolved notifications enabled. No email/chat delivery is configured. |

The base Compose file is not a current cross-VM production configuration by
itself. MLflow tracks releases; DVC versions input/approved exported bytes;
neither scrapes telemetry, supplies Grafana panels nor automatically versions
the changing ledger. The [rounds export procedure](../dvc/1_ROUNDS_VERSIONING_GUIDE.md)
bridges delayed labels to a separately reviewed dataset, not automatic retraining.

## Deployment integration and acceptance checklist

Use named persistent volumes or explicitly provisioned durable directories, distinct from a runner checkout. Configure container users/permissions, restart behavior, resource limits, scrape/report retention and log rotation. Keep databases internal; expose only approved proxy/viewer/ingestion routes. Store deployment addresses and nonsecret policy in configuration, and keep credential values external. Preserve the existing release provenance and exact model/image identities when adding monitoring hooks.

The versioned profiles are [central stack](../../deploy/monitoring/compose.yaml), [complete local integration](../../deploy/monitoring/compose.local.yaml), [independent production shipper](../../deploy/monitoring/compose.shipper.yaml), and optional [central host](../../deploy/monitoring/compose.node.yaml) / [producer host](../../deploy/monitoring/compose.producer-node.yaml) Linux exporters. Production forwarding uses authenticated HTTPS with the provisioned public CA mounted read-only; the local override explicitly enables private HTTP only for its isolated test network. The initial commissioning addresses remain in `targets/production-*.json`; they are not current discovery evidence.

**Address caveat:** the supplied November 30 record reports production
`10.17.0.162` and monitoring `10.17.0.152`, but this checkout's discovery,
Nginx and Grafana overlay still contain historical `.230`/`.166` addresses.
Host-side recovery does not update repository templates. Read the
[routing/redeployment warning](3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning)
before using them. No configuration was changed or deployed by this update.

The [production workflow](../../.github/workflows/4_deployment.yml) is now integrated with [the host runtime helper](../../scripts/deployment/producer_runtime.py) and monitored [rollout](../../scripts/deployment/rollout.py). It first admits the exact staged release/source tree, then prepares the independent shipper using `/etc/laia/config/producer.env`. This regular, non-group/world-writable file contains an installed immutable monitoring image reference, the HTTPS central address and file paths, never credential values. Administrators provision the fixed external volume `laia-production-spool`, distinct credential files `/etc/laia/secrets/ingest_token` and `/etc/laia/secrets/read_token`, and trusted public CA `/etc/laia/tls/monitor-ca.crt` before release. The production runner needs Docker/Compose access plus directory traversal for file-path validation; container UID/GID `10001:10001` must be able to read the credentials and write the spool.

`producer_runtime prepare` resolves Compose configuration without sourcing shell code, validates immutable image/resource identities and initializes only empty/current-schema storage. Schema transitions and invalid delivery checkpoints reject ordinary releases and require explicit coordinated maintenance. The helper manages only the shipper; API lifecycle remains with `rollout.py`. Normal model releases reuse the separately provisioned shipper image and external spool, without rebuilding the monitoring runtime or importing demonstration data.

Rollout receives `--monitor-volume` and `--monitor-read-token-file`; it checks candidate schema compatibility, actual UID access and token readability before changing the existing API. Candidate functional predictions run in a temporary application with monitoring disabled. The actual monitored service is checked through GET readiness and the expected feature-configuration hash, avoiding synthetic observations in the production ledger. Existing monitoring cannot silently be disabled or redirected to another volume. The previous container/configuration remains the rollback target, and the shared external volume survives API replacement. After a successful rollout the workflow checks the local forwarding runtime and adds monitoring preparation/verification outcomes to the deployment record. These versioned steps still require observed deployment evidence; an empty queue or passing local forwarding check alone does not establish cross-host delivery.

The API is owned only by `rollout.py`; the shipper profile references the explicit external spool so Compose teardown does not own the database lifecycle. See [the operator provisioning and release steps](1_LOCAL_MONITORING.md#vm-integration-and-acceptance) for the host bundle, CA, credential permissions and first initialization.

CI checks `promtool` rules/scenarios and runs an isolated full stack.
The production workflow advances the `production` registry alias only after
rollout and forwarding verification succeed. Production monitoring images
are still manually built/loaded and pinned independently; ephemeral CI image
tests do not automatically update VM3. No monitoring metric triggers automatic
model retraining/promotion/rollback.

`init --output artifacts/monitoring --with-fixture` creates fresh ignored secrets and a runtime-only synthetic build context without printing credential values. On Linux, bind-mounted secret files retain the operator's host ownership: assign directory/files to group `10001`, directory mode `0750` and file mode `0640`, then verify reads as container UID/GID `10001:10001`. Compose secret ownership declarations and Windows bind-mount success do not establish Linux readability. See the operator guide for exact preparation and preflight commands.

The following is the complete environment acceptance checklist. Executed local
checks and results are separated in [the validation evidence](2_VALIDATION.md);
an unchecked item here does not mean its local component tests are absent.

- [ ] Unit checks: hand-calculated counters/metrics; missing and zero-positive labels; support guards; numeric/categorical drift; threshold validation and version separation.
- [ ] API integration: unchanged classification bodies; one request versus multiple predictions; correlation IDs; errors counted without feature/body leakage; atomic persistence failure behavior.
- [ ] Delay/replay: labels hidden before availability; idempotent imports; correct overall and subgroup metrics after release; subgroup degradation visible even when overall results remain stable.
- [ ] Transport: authentication failure; malformed/conflicting batches; duplicate delivery; response lost after commit; restart/checkpoint recovery; exact source/central count reconciliation.
- [ ] Outage isolation: stop central monitoring while prediction/spooling continues; restart it and drain pending events without duplicates. Test local disk-write failure separately.
- [ ] Read/notification access: private/authenticated reports and metrics; authorized ingestion only; local webhook delivery; then separately approved real notification delivery.
- [ ] Metrics/dashboard: actual series scraped; panels show correct values and unknown states; rule persistence/deduplication; bounded cardinality; no secrets in labels/logs.
- [ ] Independent observation: stop the serving API/host and observe failure from another host. Stop a telemetry collector and demonstrate freshness/target-down alerting.
- [ ] Load/resource behavior: representative batch/concurrency with monitoring active; report/scrape work does not violate serving targets; queue/disk-pressure thresholds work.
- [ ] Durability: process/container restart; VM reboot; consistent off-host backup and restoration; unacknowledged events and labels reconcile after recovery.
- [ ] Production evidence: exact source/image/model/config/policy versions, observation windows, actual run/alert results and remaining limitations recorded through the authorized project evidence process.

Use synthetic fixtures and approved development/validation data for implementation tests. Do not consume protected final-test outcomes or centralized future evaluation labels to tune alert policy. Local passing tests prove component/integration behavior; VM routing, actual workload, durable host storage and external alert delivery require their own observations.

This monitoring boundary does not authorize automated model promotion, retraining or production rollback based on model metrics. Those control actions need separate quality/promotion policies and reviewed integration. ROC/PR probability metrics, statistical uncertainty, expanded feature/missingness diagnostics and calibrated seasonal references must be documented explicitly if they are added; current label/class-based reports should not be described as already providing them.

## Read-only VM verification still required

No commands in this checklist were executed for this audit. Collect sanitized
results only after VM inspection is authorized; do not print token files,
complete container environments or resolved Compose secrets.

1. **VM1:** inspect runner identities/service states, free storage and current
   staging digest; query MLflow runs/versions/aliases and artifact checksums
   through authenticated read APIs. Compare release IDs with GitHub run attempts.
2. **VM2:** use filtered `docker inspect` for image IDs, port bindings, users,
   resource limits and mount destinations; GET `/health` and `/openapi.json`.
   Inspect provisioned path ownership/modes without reading credentials.
   From the matching installed source run
   `python3 -m scripts.deployment.producer_runtime verify --env-file /etc/laia/config/producer.env --compose-file deploy/monitoring/compose.shipper.yaml`.
   This inspects local configuration and queue status; it does not start the
   shipper or demonstrate remote delivery. Inspect label as well as request
   cursors through the installed monitoring status interface.
3. **VM3:** query Prometheus `/-/ready`, `/api/v1/targets`, `/api/v1/rules`
   and `up`/`probe_success`; check effective discovery addresses and certificate
   SANs against the November IP repair. Query Grafana `/api/health` and the
   provisioned datasource/dashboard through its authenticated read API.
4. **End-to-end evidence:** reconcile existing known request/label identities
   and model/config hashes between spool and central ledger/report at a fixed
   cutoff; inspect already-recorded firing/resolved receiver evidence. Existing
   observations can be inspected without inserting synthetic production rows.
   An active outage/retry/alert exercise is a separately approved mutation.
5. **Durability/data export:** inspect existing backup verification evidence,
   cron installation/timezone, export log and CSV/sidecar presence/checksums.
   Do not run backup/export/restore or install cron as a read-only inspection.

Unknown runtime state must remain unknown until observed. The last supplied
November checks do not establish December uptime, populated-history latency,
load capacity, label completeness, backup restorability or current alert delivery.
