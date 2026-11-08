# Monitoring operation and local verification

The monitoring system records predictions durably, forwards them to authenticated central ingestion, joins delayed labels and exposes service/model/drift reports to dashboards and alerts. The [architecture and acceptance checklist](0_ARCHITECTURE.md) explains the deployment boundaries; [deployment configuration](../../deploy/monitoring/) contains the Compose, Prometheus, Grafana and Alertmanager files. Configuration and local tests do not establish that any VM is deployed.

## Environment and runtime initialization

Use the project Python 3.10 environment. From the repository root, replace `python` with `.\.laia-venv\Scripts\python.exe` in PowerShell when the environment is not activated.

```console
python -m pip install -r requirements-dev.txt -r requirements-monitoring.txt
python -m scripts.monitoring.monitoring init --output artifacts/monitoring --with-fixture
```

`init` requires a new directory. If that directory already exists, reuse its contents or choose a different fresh path rather than overwriting it. It generates distinct ingestion/read tokens, a Grafana password, and `.env` containing paths only; it never prints secret values. `--with-fixture` also trains a new synthetic predictor and prepares the allowlisted `flight-context/`. Do not commit runtime files; `artifacts/` is Git-ignored.

On Linux, file-backed Compose secrets retain host ownership and permissions; Compose's secret `uid`/`gid`/`mode` declarations do not change those bind-mounted files. Prepare the generated paths for container group `10001` without making them world-readable:

```bash
sudo chgrp 10001 artifacts/monitoring/secrets artifacts/monitoring/secrets/{ingest_token,read_token,grafana_password}
sudo chmod 0750 artifacts/monitoring/secrets
sudo chmod 0640 artifacts/monitoring/secrets/{ingest_token,read_token,grafana_password}
```

After building the monitoring image, verify reads as the actual container identity without displaying credential values:

```bash
docker run --rm --user 10001:10001 --network none --read-only --entrypoint python --mount "type=bind,source=$(pwd)/artifacts/monitoring/secrets,target=/run/secrets,readonly" laia-monitoring:local -c "from pathlib import Path; from laia_flights.monitoring_transport import read_secret; [read_secret(Path('/run/secrets') / name) for name in ('ingest_token','read_token','grafana_password')]; print('Secret files readable and valid')"
```

The helper creates the files with mode `0640` under the operator's group. A successful Windows Docker bind-mount check does not prove these Linux permissions are correct.

## Complete local container environment

Docker Engine must be running. This starts central monitoring, Prometheus, Grafana, Alertmanager, an independent HTTP probe and a local notification receiver, together with a synthetic flight API and durable shipper:

```console
docker compose --env-file artifacts/monitoring/.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.local.yaml build
docker compose --env-file artifacts/monitoring/.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.local.yaml up -d --wait
python -m scripts.deployment.smoke_api --url http://127.0.0.1:8000
python -m scripts.monitoring.validate_monitoring_stack --timeout 180
```

All published ports default to loopback. The flight API is on `8000`, the monitoring report on `8002`, Grafana on `3000`, Prometheus on `9090` and Alertmanager on `9093`. Grafana's username is `monitor`; use the generated `secrets/grafana_password` locally for its password. Its provisioned dashboard uses the configured Prometheus datasource. No external email/chat destination is configured: Alertmanager's receiver writes sanitized notifications to its own persistent volume.

The monitoring browser login also uses username `monitor`, but its password is `secrets/read_token`, not the Grafana password. Never put either value in a URL, command transcript, screenshot or project record. Monitoring authentication is:

| Route | Access |
| --- | --- |
| `GET /healthz` | Minimal public readiness only |
| `GET /report`, `/metrics` | Read Bearer token, or browser Basic login |
| `POST /ingest` | Ingestion Bearer token only |
| Ground-truth labels | Local operator CLI only |

Read and ingestion tokens must differ and contain at least 24 visible ASCII characters. `serve` accepts `--ingest-token-file` / `--read-token-file`, or `MONITORING_INGEST_TOKEN` / `MONITORING_READ_TOKEN`. It defaults to `127.0.0.1`; explicit `--host 0.0.0.0` is for an isolated container/private listener behind the selected access controls. The central service and notification receiver use Waitress from `requirements-monitoring.txt`. The existing inference entry point still uses the project's Flask server; this change does not establish its final production serving configuration.

## Deterministic delayed-label demonstration

Run this separate demonstration to exercise calculations without Docker or production access:

```console
python -m scripts.monitoring.monitoring demo --output artifacts/monitoring-demo
```

The destination must be new. It creates its own trusted `fixture-model.joblib`, `events.sqlite3`, `labels.jsonl`, `flight-labels.csv`, `pending.json` and `evaluated.json`. The CSV contains 12 distinct scheduled-flight identities linked to 120 predictions; `labels.jsonl` retains the equivalent internal-ID form. All data and deliberately injected degradation are synthetic. The baseline observations are on 1 March 2023; current observations are on 2 March. Labels become available at 13:00 UTC on 2 March. The 12:00 report must retain pending labels; the 14:00 report can evaluate them. Recorded cutoffs simulate delayed availability without waiting in real time. These results are monitoring integration evidence, not flight-model performance measurements.

Recreate the evaluated report, or serve its authenticated dashboard:

```console
python -m scripts.monitoring.monitoring report --db artifacts/monitoring-demo/events.sqlite3 --start 2023-03-02T00:00:00Z --end 2023-03-02T12:00:00Z --as-of 2023-03-02T14:00:00Z --baseline-start 2023-03-01T00:00:00Z --baseline-end 2023-03-01T12:00:00Z
python -m scripts.monitoring.monitoring serve --db artifacts/monitoring-demo/events.sqlite3 --start 2023-03-02T00:00:00Z --end 2023-03-02T12:00:00Z --as-of 2023-03-02T14:00:00Z --baseline-start 2023-03-01T00:00:00Z --baseline-end 2023-03-01T12:00:00Z --ingest-token-file artifacts/monitoring/secrets/ingest_token --read-token-file artifacts/monitoring/secrets/read_token --port 8002
```

Choose an unused port if Compose is already serving on `8002`. Reports without explicit boundaries use the preceding seven days for model/label metrics and the last five minutes for service metrics (`--service-window-seconds 300`); this keeps the 48-hour label grace period observable without delaying service alerts. `--baseline-previous-window` selects the preceding equally sized model reference window. Explicit `--start`/`--end` apply the same window to service/model calculations for historical replay. `window.service_start` / `service_end` expose the actual service boundaries. `--output` writes a new JSON report file and refuses to overwrite an existing file.

## Attach and forward prediction events

For a host-process example, use the trusted fixture generated by `init`:

```console
python flight_app.py --model artifacts/monitoring/fixture-model.joblib --monitor-db artifacts/monitoring/producer.sqlite3 --monitor-read-token-file artifacts/monitoring/secrets/read_token --host 127.0.0.1 --port 8001
```

Only load models from trusted training runs; joblib/pickle can execute code. Monitoring is disabled unless `--monitor-db` is supplied. The model identity is its file SHA-256; the configuration hash is stored separately. The optional producer read token enables its authenticated `/metrics` queue exporter. A monitored API persists each request status/latency and every successful prediction; health/schema/metrics requests are excluded. One ten-flight batch is one request and ten predictions. The public `instances`/`classifications` bodies are unchanged.

The response header `X-Request-ID` identifies the request. Prediction IDs are `<request-id>:<zero-based-position>`; the third row is `<request-id>:2`. These IDs track individual predictions and remain stable across transport retries. Released outcomes can also be joined by the complete scheduled-flight identity, without requiring the evaluator to return an internal prediction ID.

With monitoring enabled, a request may include `OP_CARRIER_FL_NUM` or its BTS alias `Flight_Number_Reporting_Airline`. The flight number is retained separately from model features together with `FL_DATE`, `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST` and `CRS_DEP_TIME`. The supported BTS aliases are `FlightDate`, `Reporting_Airline`, `Origin`, `Dest` and `CRSDepTime`. Flight numbers such as `7` and `0007` normalize to the same string identifier. Supplying a flight number opts into identity recording when all six identity fields are valid and unambiguous. If any is invalid, missing or ambiguous (for example both flight-number aliases), the prediction still succeeds with the same response as without monitoring; that row is stored with an unknown identity and cannot later be joined by flight. Requests without a flight number keep their previous behavior, but cannot later be joined automatically by flight identity. The current `extra_fields: ignore` profile accepts this optional metadata; strict reject profiles continue to enforce their existing input allowlist. The prediction body, model inputs, feature profile and configuration hash are unchanged.

If the local ledger cannot commit, the API returns `503 {"error":"monitoring_unavailable"}` instead of acknowledging an unrecorded prediction. A remote central outage does not block inference while local persistence works: the separate shipper retains and retries the unacknowledged queue.

```console
python -m scripts.monitoring.monitoring ship --db artifacts/monitoring/producer.sqlite3 --target http://127.0.0.1:8002 --token-file artifacts/monitoring/secrets/ingest_token --interval 5 --allow-http
python -m scripts.monitoring.monitoring status --db artifacts/monitoring/producer.sqlite3
python -m scripts.monitoring.monitoring backup --db artifacts/monitoring/producer.sqlite3 --output artifacts/monitoring/backups/producer-001.sqlite3
```

`ship` defaults to one batch of at most 100 requests and exits; `--interval 5` retries in a worker loop. Production targets require HTTPS; `--allow-http` is an explicit trusted private/local test exception. Exact replay is idempotent; the durable checkpoint advances only after verified acknowledgement. The ledger must already exist. `backup` uses SQLite's consistent backup API and requires a fresh destination; separately prove restoration on the intended storage.

## Import labels into the evaluated ledger

For results identified by flight, use `--match-flight` with a UTF-8 BTS-style CSV or flat JSON Lines file:

```console
python -m scripts.monitoring.monitoring labels --db central.sqlite3 --input released-flights.csv --match-flight --available-at 2026-11-06T15:00:00Z
```

The file must contain all six flight identity fields under their canonical names or the aliases above, plus either `classification` or arrival delay `ARR_DELAY` / `ArrDelay`. The importer maps delay below 15 minutes to `on_time`, 15–below 60 to `moderate_delay`, and 60 or more to `severe_delay`; early arrivals remain on time. If classification and delay are both present, they must agree. A row whose `CANCELLED` / `Cancelled` or `DIVERTED` / `Diverted` flag is nonzero has no delay class: it is skipped and counted as `ineligible_rows`, so a raw BTS release need not be pre-filtered. Missing flags mean that filtering was already performed; malformed flag values still reject the import. Other unused BTS fields do not become stored identity or model inputs.

CSV is detected by the `.csv` extension and may contain a UTF-8 BOM. Numeric CSV text is converted explicitly; JSON Lines retains the stricter JSON types. For example, a flat JSON Lines outcome can use:

```json
{"FlightDate":"2023-03-02","Reporting_Airline":"AA","Flight_Number_Reporting_Airline":"0007","Origin":"JFK","Dest":"LAX","CRSDepTime":900,"ArrDelay":75,"Cancelled":0,"Diverted":0,"available_at":"2023-03-02T16:00:00Z"}
```

`available_at` is when the outcome was released or became available to this system, not the flight's arrival timestamp. Supply it per row or with `--available-at`; if both are present, they must agree. Matching uses the complete identity and labels every matching prediction made before or at that availability time, across requests and model versions. Add `--model-version` to restrict the import to one recorded model. Reports still count predictions, so repeated predictions of one physical flight remain separate evaluated observations.

A malformed/incomplete flight identity or a conflicting outcome rejects the entire batch without partial label updates. A well-formed outcome for a flight with no prediction at or before its availability (the normal case for most rows of a released BTS file) is skipped and counted as `unmatched_flights`; add `--require-all-matched` to reject the whole file instead, for curated files that must match exactly. The importer never picks the first candidate or the closest departure time. Repeated flight outcomes are deduplicated; a repeated import, or a cumulative release that republishes the same class with a later `--available-at`, does not double-count existing labels and keeps their first recorded availability. The summary reports matched and unmatched flights, matched predictions, inserted labels, duplicates and ineligible rows. The common CSV/JSONL adapter is implemented, while the evaluator's actual field format and identity coverage still require verification before real-data acceptance.

The demonstration's flight CSV can be re-imported to exercise exact matching and retry safety; because the demo already imported it, this reports 12 matched flights, 120 matched predictions and 120 duplicates:

```console
python -m scripts.monitoring.monitoring labels --db artifacts/monitoring-demo/events.sqlite3 --input artifacts/monitoring-demo/flight-labels.csv --match-flight --available-at 2023-03-02T13:00:00Z
```

The existing internal-ID mode remains available. Supply UTF-8 JSON Lines, one known prediction per row, without `--match-flight`:

```json
{"prediction_id":"<request-id>:0","classification":"severe_delay","available_at":"2026-11-06T15:00:00Z"}
```

Replace the placeholder and use the true label-availability timestamp. Valid classes are `on_time`, `moderate_delay` and `severe_delay`. Both import modes write to the central ledger after forwarding; importing only into the producer does not transfer ground truth through the event shipper. Do not mix `prediction_id` and flight identity matching in one input row.

```console
python -m scripts.monitoring.monitoring labels --db artifacts/monitoring-demo/events.sqlite3 --input labels.jsonl
```

For the container central ledger, pipe the approved file directly into the local
CLI. This works with its read-only filesystem; copying into the container root
using `docker compose cp` is not required. In PowerShell:

```console
Get-Content -Raw -Encoding utf8 released-flights.csv | docker compose --env-file artifacts/monitoring/.env -f deploy/monitoring/compose.yaml exec -T monitoring python -m scripts.monitoring.monitoring labels --db /state/events.sqlite3 --input - --input-format csv --match-flight --available-at 2026-11-06T15:00:00Z
```

In Bash, redirect the file to the same command with `< released-flights.csv`
instead of using `Get-Content`. `--input-format jsonl` supports piped JSON Lines.

Both modes validate atomically. Retries of the same class do not double-count, including a later republication; the first recorded availability is kept. A changed class or an availability earlier than the recorded one is a conflicting correction and rejects the batch. Internal-ID mode rejects unknown prediction IDs; flight mode reports unmatched flights. Internal-ID mode also rejects a label available before its identified prediction. Flight matching selects only predictions made before or at outcome availability, so later predictions of the same flight remain unlabeled. Preserve files for retry when labels arrive centrally before their predictions: those flights are reported as unmatched, and re-importing the same file with the same `--available-at` after forwarding catches up labels them without duplicating existing labels. Corrections require an explicit future correction protocol.

## Reports, thresholds and alert meaning

- Windows are `[start, end)` by request observation time, with offset-aware timestamps and `start < end <= as_of`. Labels/predictions after `as_of` are hidden. Explicit reference windows must be earlier/disjoint; omit the reference when a comparison is not justified. `--model-version` filters an artifact.
- Performance is separate by model/configuration and overall/airline/origin group: accuracy, fixed-three-class macro-F1, confusion matrix, severe recall and label coverage. No labels means null metrics and `awaiting_labels`; no true severe cases means null severe recall. Insufficient groups expose diagnostics but suppress corresponding alerts.
- Input drift uses categorical total variation and numeric empirical-CDF maximum distance. Reports also expose prediction-distribution drift and categories new to the selected baseline. These are descriptive differences, not significance tests or proof of model degradation. Ordered HHMM has a midnight boundary that needs domain interpretation.
- The example label policy allows 48 hours before judging missing ground truth and requires mature-label coverage of 0.8, with minimum support. Pending observations still within that grace period do not trigger late-label alarms. Check the actual release cadence before accepting these defaults.
- Classification request latency covers application work through prediction, excluding the SQLite commit, proxy/network and response delivery. The independent HTTP probe observes round-trip service health. Separate 4xx client errors from 5xx server failures.
- Model/service thresholds are illustrative until calibrated. `--thresholds` accepts a JSON object using the [deployed threshold keys](../../deploy/monitoring/thresholds.json), including `expected_label_delay_seconds` and `min_mature_label_coverage`. Prometheus rules apply persistence before Alertmanager routing; the local sink records sanitized alerts and sends no external messages.

Missing/low-support data and a quiet alert stream do not establish good performance. Review coverage, reference comparability and subgroup support before interpreting a change. Keep final-test outcomes and future centralized evaluation data out of alert-policy tuning. The class-based ledger does not provide probability ROC/PR metrics or statistical uncertainty estimates.

## VM integration and acceptance

For VM3, use `compose.yaml` behind the configured HTTPS ingress. The production workflow now prepares VM2's independent forwarding runtime through `scripts.deployment.producer_runtime`, then passes its persistent volume and read-token file to `scripts/deployment/rollout.py`. This is the versioned source integration; it does not by itself prove that the corresponding GitHub workflow has run or that a server release succeeded. Configure actual TLS routes and scrape/probe target files; the commissioned VM addresses are in `targets/production-*.json`.

### Provision the production runtime before a release

Install a verified monitoring image on VM2 and pin its immutable local image ID or registry digest. Prepare the regular host file `/etc/laia/config/producer.env`; it contains addresses, public identities and file paths only, with this shape after replacing the placeholders:

```dotenv
LAIA_MONITORING_IMAGE=sha256:<installed-monitoring-image-id>
MONITOR_URL=https://<monitoring-host>
LAIA_INGEST_TOKEN_FILE=/etc/laia/secrets/ingest_token
LAIA_READ_TOKEN_FILE=/etc/laia/secrets/read_token
LAIA_MONITOR_CA_FILE=/etc/laia/tls/monitor-ca.crt
```

The environment file must not be group/world writable. Provision distinct credential files at those paths as `root:10001`, mode `0640`, and the trusted public CA certificate as mode `0644`. Grant the production runner directory traversal where needed so it can resolve the credential mount paths; the container's UID/GID `10001:10001` reads the files. The runner also needs the intended Docker/Compose access. Do not copy the CA private key or VM3's server private key to VM2 or the repository. VM2's own HTTPS ingress uses its separately provisioned server key.

Create the external volume `laia-production-spool` once, then initialize the installed runtime. For a host bundle under `/opt/laia/monitoring/current`, run from that directory:

```bash
docker volume create laia-production-spool
python3 -m scripts.deployment.producer_runtime prepare --env-file /etc/laia/config/producer.env --compose-file deploy/monitoring/compose.shipper.yaml
python3 -m scripts.deployment.producer_runtime verify --env-file /etc/laia/config/producer.env --compose-file deploy/monitoring/compose.shipper.yaml
```

The host bundle must include `scripts/__init__.py`, `scripts/deployment/producer_runtime.py` and its `scripts/deployment/release.py` dependency. The dedicated monitoring image does not need the host release helpers. The external volume is shared by the API and shipper and is not owned or removed by Compose. Its filesystem must be writable by UID/GID `10001:10001`. Do not run a fixture/demo initializer against this production volume.

`prepare` resolves Compose's `--env-file` configuration without sourcing shell code. It rejects mutable monitoring image tags, changed production volume/credential/CA paths, plaintext transport and a forwarding configuration that also manages an API container. Its initializer validates credential readability, the CA certificate and the delivery checkpoint. It accepts empty/current version-3 storage; older schemas require a coordinated maintenance operation with writers stopped. It starts only the separate shipper, without replacing the running API.

`verify` confirms the local forwarding runtime and reports checkpoint/pending counts. An empty queue does not exercise a remote delivery, and a central outage may leave pending events while prediction remains available. Use central counts, queue freshness and the environment acceptance checks to establish actual forwarding.

### Normal production releases and rollback

The [production workflow](../../.github/workflows/4_deployment.yml) retains the existing staged-release/source-tree checks and immutable serving-image/model verification. After chain admission it calls `producer_runtime prepare`, exports only the fixed volume and credential **path** to the rollout step, and supplies `--monitor-volume` plus `--monitor-read-token-file`. The administrator-provisioned immutable shipper image is reused; normal model releases do not rebuild it or migrate its schema.

Rollout checks storage access, candidate schema compatibility and credential readability before stopping the old API. Candidate prediction tests run with monitoring disabled in a temporary process. Readiness checks against the actual monitored service use only `GET /health`; they do not post synthetic flights into the production ledger. The running service must expose `ready: true`, `monitoring_ready: true` and the expected feature-configuration hash. Rollback restores the previous container with its original configuration, and the external spool remains in place. A future release cannot silently disable existing monitoring or select a replacement spool.

The workflow verifies the forwarding runtime after a successful rollout and records the preparation/verification outcomes alongside the deployment record. This preserves the separation between API release success and evidence of monitoring preparation. Staging remains independent: its current workflow does not send events to the production ledger. Any later staging monitoring must use separate storage, credentials and evaluated data.

### Optional Linux host metrics

Linux host metrics are optional deployment profiles. Configure permitted private scrape addresses explicitly; defaults publish node metrics on loopback, so cross-host scraping needs a deliberate firewall/proxy route. The VM2 command below adds only the exporter alongside the independent shipper; it does not start another API.

```console
docker compose --env-file artifacts/monitoring/.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.node.yaml --profile linux-host up -d --wait
docker compose --env-file /etc/laia/config/producer.env -f deploy/monitoring/compose.shipper.yaml -f deploy/monitoring/compose.producer-node.yaml --profile linux-host up -d --wait node-exporter
```

Runtime ledgers, queue checkpoints, label state and monitoring history use separate persistent storage. They must survive process/container restarts and must not be copied into build contexts. Set retention, disk reserves, access controls, consistent off-host backups and a restore procedure before accepting real traffic.

Run focused monitoring tests, the full suite and the configuration/rule checks described in the deployment files. Exercise central outage/recovery, replay without duplicates, delayed/subgroup labels, local disk failure, independent serving outage detection and notification delivery. Actual test results must be reported from executed checks; Compose files and passing calculations alone do not prove production operation. Use the [full acceptance checklist](0_ARCHITECTURE.md#deployment-integration-and-acceptance-checklist) for VM routing, workload/resource limits, reboot and restore evidence.
