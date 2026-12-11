# Monitoring operation and local verification

The monitoring system records predictions durably, forwards them to authenticated central ingestion, joins delayed labels and exposes service/model/drift reports to dashboards and alerts. The [architecture and acceptance checklist](0_ARCHITECTURE.md) explains the deployment boundaries; [deployment configuration](../../deploy/monitoring/) contains the Compose, Prometheus, Grafana and Alertmanager files. Configuration and local tests do not establish that any VM is deployed.

Updated 8 December 2026 for schema v4 and the
[supplied work summary](6_MONITORING_WORK_SUMMARY_PT.md). Historical
commissioning/cutover/November 30 recovery are recorded there, not repeated live
here. Before VM commands, resolve the [old-IP template mismatch](3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning).
Do not run local fixture/demo initialization against a production ledger.

## Environment and runtime initialization

Use the project Python 3.10 environment. From the repository root, replace `python` with `.\.laia-venv\Scripts\python.exe` in PowerShell when the environment is not activated.

```console
python -m pip install -r requirements-dev.txt -r requirements-monitoring.txt
python -m scripts.monitoring.monitoring init --output artifacts/monitoring --with-fixture
```

`init` requires a new directory. If that directory already exists, reuse its contents or choose a different fresh path rather than overwriting it. It generates distinct ingestion/read tokens and a Grafana password, writes their paths to `.env`, and keeps their values out of the command output. The generated `.env` sets `LAIA_REPORT_INTERVAL_SECONDS=5` for local runs and CI. `--with-fixture` also trains a new synthetic predictor and prepares the allowlisted `flight-context/`. Do not commit runtime files; `artifacts/` is Git-ignored.

On Linux, file-backed Compose secrets retain host ownership and permissions; Compose's secret `uid`/`gid`/`mode` declarations do not change those bind-mounted files. Prepare the generated paths for container group `10001` without making them world-readable:

```bash
sudo chgrp 10001 artifacts/monitoring/secrets artifacts/monitoring/secrets/{ingest_token,read_token,grafana_password}
sudo chmod 0750 artifacts/monitoring/secrets
sudo chmod 0640 artifacts/monitoring/secrets/{ingest_token,read_token,grafana_password}
```

After building the monitoring image, verify reads as the actual container identity without displaying credential values:

```bash
docker run --rm --user 10001:10001 --network none --read-only --entrypoint python --mount "type=bind,source=$(pwd)/artifacts/monitoring/secrets,target=/run/secrets,readonly" laia-monitoring:local -c "from pathlib import Path; from laia_flights.monitoring.transport import read_secret; [read_secret(Path('/run/secrets') / name) for name in ('ingest_token','read_token','grafana_password')]; print('Secret files readable and valid')"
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
| BTS/internal-ID label import | Protected local operator CLI |
| Leaderboard callback | VM2 `POST /labels`, then v4 label-event forwarding to VM3 |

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

Choose an unused port if Compose is already serving on `8002`. `/report` defaults to `live` over three days. Use `/report?mode=sandbox` for its one-hour window or `/report?mode=manual` for requests without a mode. Service metrics use six hours for live and manual and the sandbox window for sandbox. `--model-window-seconds`, `--sandbox-window-seconds` and `--service-window-seconds` adjust these windows. An explicit `--start` sets the same start for the service and model windows. `--baseline-previous-window` uses the preceding window for the same mode. `/report` and `/metrics` read the cache refreshed by `--report-interval-seconds` (60 seconds by default). A `serve` instance with a fixed `--as-of` is for historical replay only and should stay out of Prometheus scrape targets to avoid triggering `LAIAMonitorReportStale`.

## Attach and forward prediction events

For a host-process example, use the trusted fixture generated by `init`:

```console
python flight_app.py --model artifacts/monitoring/fixture-model.joblib --monitor-db artifacts/monitoring/producer.sqlite3 --monitor-read-token-file artifacts/monitoring/secrets/read_token --host 127.0.0.1 --port 8001
```

Only load models from trusted training runs; joblib/pickle can execute code.

Monitoring is enabled with `--monitor-db`. The monitored API records each `/classify` request and every ordered prediction, including `on_time` fallback rows marked with `fallback`. Fallback rows retain the airline and origin airport when those fields parse successfully. The API accepts up to 2,000 rows and an 8 MiB body. Only `instances` is required. Optional `request_id` correlates the evaluator's outcomes, while `mode` accepts `live` or `sandbox` and defaults to `manual`.

The response header `X-Request-ID` identifies the request. Prediction IDs are `<request-id>:<zero-based-position>`; the third row is `<request-id>:2`. These IDs track individual predictions and remain stable across transport retries. Released outcomes can also be joined by the complete scheduled-flight identity, without requiring the evaluator to return an internal prediction ID.

With monitoring enabled, a request may include `OP_CARRIER_FL_NUM` or its BTS alias `Flight_Number_Reporting_Airline`. When the full scheduled flight identity can be parsed, the API keeps it as separate metadata for the optional flight-identity import. The inference path uses the loaded model's pre-departure fields.

If the local ledger cannot commit, the API returns `503 {"error":"monitoring_unavailable"}` instead of acknowledging an unrecorded prediction. A remote central outage does not block inference while local persistence works: the separate shipper retains and retries the unacknowledged queue.

```console
python -m scripts.monitoring.monitoring ship --db artifacts/monitoring/producer.sqlite3 --target http://127.0.0.1:8002 --token-file artifacts/monitoring/secrets/ingest_token --interval 5 --allow-http
python -m scripts.monitoring.monitoring status --db artifacts/monitoring/producer.sqlite3
python -m scripts.monitoring.monitoring backup --db artifacts/monitoring/producer.sqlite3 --output artifacts/monitoring/backups/producer-001.sqlite3
```

`ship` sends requests before labels and advances their independent cursors after VM3 confirms each delivery. `--interval 5` retries in a worker loop. The VM2 spool removes expired requests only after both their request and any label events are acknowledged. VM3 removes expired ledger entries. Default retention is 24 hours for sandbox and 30 days for live and manual. Set `LAIA_SANDBOX_RETENTION_SECONDS` and `LAIA_LIVE_RETENTION_SECONDS` on the respective Compose runtimes to override it.

## Receive leaderboard labels

The evaluator posts `request_id`, `mode`, `labels` and `outcomes` to `/labels`. The label and outcome arrays follow the original `instances` order. A valid callback returns HTTP 200 with `status: received` and counts. Only a missing or unusable `mode`, `request_id`, `labels` array or `outcomes` array returns 400. A position with an unknown label or a non-object outcome is skipped and counted as `invalid`. The API matches every stored prediction for that mode and external request ID, keeps the first label availability at receipt time, and stores outcome JSON separately for monitoring. A stored attempt whose batch size differs from the callback is not labelled; its predictions count as `conflicts`. The producer `/metrics` exposes `laia_monitor_label_deliveries_total{mode,status}` and `laia_monitor_label_rows_total{mode,result}`, and the API logs a warning for each rejected or partially applied callback. On `/classify`, an unusable `mode` or `request_id` is recorded as `manual` or absent instead of rejecting the batch. VM3's `/ingest` accepts both the original request-only payload and deliveries with labels.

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

Replace the placeholder and use the true label-availability timestamp. Valid
classes are `on_time`, `moderate_delay` and `severe_delay`. Both CLI import
modes target the selected database; prefer the central evaluated ledger after
prediction forwarding. Unlike the pre-v4 transport, the current shipper also
forwards durable producer label events through an independent ACK-gated
cursor, including `/labels` callbacks. Do not mix `prediction_id` and flight
identity matching in one input row.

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

## Preserve labelled rounds for DVC

The merged `export-labelled` operator command preserves non-fallback,
labelled predictions from a **backup copy**, before normal ledger retention
removes the source rows. It defaults to live/manual modes, excludes sandbox
unless explicitly requested, and includes only labels available at `--as-of`.
For example, against an existing approved backup and a fresh output path:

```bash
python -m scripts.monitoring.monitoring export-labelled \
  --db <ledger-backup>.sqlite3 --day 2026-12-05 \
  --as-of 2026-12-06T13:15:00Z \
  --output data/rounds/rounds-2026-12-05.csv.gz
```

`--day` selects one nonoverlapping UTC day and requires a cutoff at least 12 hours
after it ends; it does not prove that no later labels can arrive. The command
refuses existing output/data-sidecar paths. Fixed snapshot/cutoff exports have
deterministic CSV/gzip bytes; `.meta.json` retains mode/window/cutoff, counts,
columns and SHA-256. Outcome fields remain supervision/evaluation evidence,
not legal pre-departure features.

The [VM3 script and cron](../../deploy/monitoring/export-rounds.sh) make one
consistent ledger backup, retry unexported days among the previous three days,
and place files under `/srv/laia/rounds-exports/`. The 13:15 cron schedule assumes
UTC host scheduling. Neither script nor cron registers a DVC version, pushes
files, retrains or deploys models. Installation needs an approved monitoring
image/configuration, storage permissions and a verified dry run; existing
files are not refreshed for newly arriving labels.

Use the [DVC setup/commissioning guide](../dvc/0_SETUP_AND_USAGE.md#daily-export-on-vm3-cron)
and [manual reviewed versioning procedure](../dvc/1_ROUNDS_VERSIONING_GUIDE.md).
The feature handoff records no real export or installed/verified cron; source
and synthetic validation do not establish current VM operation. These
labelled exports also do not replace full-ledger backups and restore testing.

## Reports, thresholds and alert meaning

- Windows are `[start, end)` by request observation time, with offset-aware timestamps and `start < end <= as_of`. Labels/predictions after `as_of` are hidden. Explicit reference windows must be earlier/disjoint; omit the reference when a comparison is not justified. `--model-version` filters an artifact.
- Performance is separate by model/configuration and overall/airline/origin group: accuracy, fixed-three-class macro-F1, confusion matrix, severe recall and label coverage. No labels means null metrics and `awaiting_labels`; no true severe cases means null severe recall. Insufficient groups expose diagnostics but suppress corresponding alerts.
- Input drift uses categorical total variation and numeric empirical-CDF maximum distance. Reports also expose prediction-distribution drift and categories new to the selected baseline. These are descriptive differences, not significance tests or proof of model degradation. Ordered HHMM has a midnight boundary that needs domain interpretation.
- The example policy allows one day before judging missing ground truth. Reports include `label_delay_seconds.p50` and `label_delay_seconds.p95` for recent receipts, including labels for predictions that have aged out of the model window. Use these measurements to tune `expected_label_delay_seconds` in `thresholds.json`. The Grafana mode selector defaults to live and Model performance shows the fallback ratio. It also compares predicted and actual class shares over the same labelled predictions in the model window (`laia_monitor_class_share`; predicted in blue, actual in grey) and has a **Performance by flight date** table: one row per `FL_DATE` over all retained predictions (30 days for live), with labelled share, accuracy, macro-F1, severe recall and moderate/severe predicted versus actual shares (`laia_monitor_flight_date_*`). SQLite groups the rows, at most the 31 newest dates per model are exported, and dates never raise alerts. Recent dates fill in as labels arrive. Pick one model version for both panels.
- Classification request latency covers application work through prediction, excluding the SQLite commit, proxy/network and response delivery. The independent HTTP probe observes round-trip service health. Separate 4xx client errors from 5xx server failures.
- Model/service thresholds are illustrative until calibrated. `--thresholds` accepts a JSON object using the [deployed threshold keys](../../deploy/monitoring/thresholds.json), including `expected_label_delay_seconds` and `min_mature_label_coverage`. Prometheus rules apply persistence before Alertmanager routing; the local sink records sanitized alerts and sends no external messages.
- Prometheus raises `LAIAMonitorReportStale` when the latest report stays more than five minutes old for two minutes.
- Prometheus raises `LAIAFallbackRatioHigh` when more than 20% of live or sandbox predictions fall back to `on_time` for 15 minutes. Sandbox is included because its one-hour window reveals an input-format change first. A fixed `--as-of` replay keeps its history: it skips retention cleanup and rejects labels whose predictions are missing instead of counting them as expired.

Missing/low-support data and a quiet alert stream do not establish good performance. Review coverage, reference comparability and subgroup support before interpreting a change. Keep final-test outcomes and future centralized evaluation data out of alert-policy tuning. The class-based ledger does not provide probability ROC/PR metrics or statistical uncertainty estimates.

## VM integration and acceptance

For VM3, use `compose.yaml` behind the configured HTTPS ingress. The production workflow prepares VM2's independent forwarding runtime through `scripts.deployment.producer_runtime`, then passes its persistent volume and read-token file to `scripts/deployment/rollout.py`. This is versioned source integration; it does not itself prove a workflow or server release succeeded. Configure actual TLS routes and scrape/probe targets: `targets/production-*.json` still contains initial commissioning addresses, not current discovery evidence.

The checked-in target/overlay addresses are historical and differ from the
reported November 30 repaired hosts; they are not current host-discovery proof.
Production monitoring images/VM3 configuration still require manual reviewed
updates. CI validates isolated stacks; it does not automatically publish or
roll out the production monitoring image.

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

Use the reviewed source bundle for the host helpers, including `scripts/deployment` and `laia_flights/monitoring/store.py`. The external volume is shared by the API and shipper. Its filesystem must be writable by UID/GID `10001:10001`. Do not run a fixture/demo initializer against this production volume.

`prepare` validates the immutable image, mounted credentials, CA and delivery cursors. It starts the separate shipper. All runtime checks accept v4 or an empty database. A v3 database requires reinitialization.

`verify` confirms the local forwarding runtime and reports checkpoint/pending counts. An empty queue does not exercise a remote delivery, and a central outage may leave pending events while prediction remains available. Use central counts, queue freshness and the environment acceptance checks to establish actual forwarding.

### Reinitialize test ledgers for v4

Pause the old producers and stop all writers before backing up each ledger. In the corresponding mounted runtime, run `python -m scripts.monitoring.monitoring backup --db <database> --output <fresh-backup-path>`. Verify the backup opens and contains the v3 data. Then remove only the old database and its `-wal`/`-shm` sidecars from the volume and start the v4 runtime to initialize a fresh ledger.

1. Reinitialize VM3's `/state/events.sqlite3` and start the v4 central service with the updated monitoring and HTTPS ingress configuration.
2. Stop and remove the old `flight-api` container on VM2 before backing up the spool. Reinitialize `/spool/events.sqlite3` and start the v4 spool initializer and shipper. Treat the first v4 API release as a fresh deployment. The API will be briefly unavailable during the cutover, and a failed deployment will have no previous container to roll back to. Ensure the public API proxy forwards `/labels` and accepts 8 MiB bodies for both leaderboard routes.
3. Run the API release workflow. Keep the v3 image and its matching ledger backup for a manual restore if needed.

### Normal production releases and rollback

The [production workflow](../../.github/workflows/4_deployment.yml) retains the existing staged-release/source-tree checks and immutable serving-image/model verification. After chain admission it calls `producer_runtime prepare`, exports only the fixed volume and credential **path** to the rollout step, and supplies `--monitor-volume` plus `--monitor-read-token-file`. The administrator-provisioned immutable shipper image is reused; normal model releases do not rebuild it or migrate its schema.

Rollout checks storage access, candidate schema compatibility and credential readability before stopping the old API. Candidate prediction tests run with monitoring disabled in a temporary process. Readiness checks against the actual monitored service use only `GET /health`; they do not post synthetic flights into the production ledger. The running service must expose `ready: true`, `monitoring_ready: true` and the expected feature-configuration hash. Rollback restores the previous container with its original configuration, and the external spool remains in place. A future release cannot silently disable existing monitoring or select a replacement spool.

The workflow verifies the forwarding runtime after a successful rollout and records the preparation/verification outcomes alongside the deployment record. This preserves the separation between API release success and evidence of monitoring preparation. Staging remains independent: its current workflow does not send events to the production ledger. Any later staging monitoring must use separate storage, credentials and evaluated data.

### Optional Linux host metrics

Linux host metrics are optional deployment profiles. Configure permitted private scrape addresses explicitly; defaults publish node metrics on loopback, so cross-host scraping needs a deliberate firewall/proxy route. The VM2 command below adds only the exporter alongside the independent shipper; it does not start another API.

**Not commissioned in the supplied operational record:** `targets/nodes.json`
is empty. Four host rules exist but provide no current CPU/memory/disk
coverage. The commands below are optional provisioning instructions, not
evidence of installed exporters or authorization to install them.

```console
docker compose --env-file artifacts/monitoring/.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.node.yaml --profile linux-host up -d --wait
docker compose --env-file /etc/laia/config/producer.env -f deploy/monitoring/compose.shipper.yaml -f deploy/monitoring/compose.producer-node.yaml --profile linux-host up -d --wait node-exporter
```

Runtime ledgers, queue checkpoints, label state and monitoring history use separate persistent storage. They must survive process/container restarts and must not be copied into build contexts. Set retention, disk reserves, access controls, consistent off-host backups and a restore procedure before accepting real traffic.

Run focused monitoring tests, the full suite and the configuration/rule checks described in the deployment files. Exercise central outage/recovery, replay without duplicates, delayed/subgroup labels, local disk failure, independent serving outage detection and notification delivery. Actual test results must be reported from executed checks; Compose files and passing calculations alone do not prove production operation. Use the [full acceptance checklist](0_ARCHITECTURE.md#deployment-integration-and-acceptance-checklist) for VM routing, workload/resource limits, reboot and restore evidence.
