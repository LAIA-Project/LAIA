# Monitoring server commissioning — 6 November 2026

This is technical evidence from the two actual project servers over the VPN.
It is not a chat transcript, an approved GitHub release, or a measurement of
real flight-model quality. Source changes remain uncommitted on
`codex/monitoring-local-loop`.

## Deployed scope

| Host | Verified role | Result |
| --- | --- | --- |
| VM1, `10.17.0.202` | Training / Staging | Inspected only; unchanged |
| VM2, `10.17.0.230` | Existing prediction service and new monitoring producer | Healthy |
| VM3, `10.17.0.166` | Central monitoring and dashboards | Six services healthy |

VM3 received Docker 29.9.2, Compose 5.7.0 and Nginx. VM2 received its missing
Compose plugin; its existing Docker 29.9.2 engine was retained. No VM was
rebooted. The training pipeline, Staging service, feature processing and model
training were not changed.

The existing production Nginx upstream was corrected from `127.0.0.1:8001`
to `127.0.0.1:8000`. The original site was backed up under
`/srv/laia/monitoring-backups/nginx-20261106T193929Z`. Configuration validation,
reload and both backend/proxy health checks passed; the former 502 became 200.

The production container now enables monitoring and mounts the fixed external
`laia-production-spool` volume. A separate `laia-producer` Compose project owns
only spool initialization and the shipper. Its preparation/verification also
ran successfully as the actual `runner-production` account. The old serving
image remains tagged for recovery.

## Version and model identity

The base Git revision is `6d67a061cac2c11e43451d551ec9fef4cebe13f4`.
The allowlisted source archive SHA-256 is
`e160756ab0be483145bb5a6196f5b980712c2136509b80215669161920cc100a`.
The root-owned installed release is
`/opt/laia/monitoring/releases/20261106-e160756ab0be`, reached through
`/opt/laia/monitoring/current`.

| Artifact | Verified identifier |
| --- | --- |
| Monitoring image | `sha256:5ed9e3b22c03f524408ffe351918561e4b081e9dc0fc338df54830bc60db275a` |
| Serving image with monitoring | `sha256:bf17b20671ca19691abbe30f1cb0b78685efa12a3756b1b887ad87da4cae43da` |
| Retained original serving image | `sha256:179675ec1134d7de08b1dca2cfbafdef37a5c1c22353d31261b65a2cb750eb44` |
| Model file SHA-256, before and after | `c38cc0b17efa2ffac0bbb47cf9b1c37a39c3a927a7888795108b789ea98bc489` |
| Model feature-configuration SHA-256 | `961f729fc149a0ebddae389ae0ee63197bbf98c2fc16377fbfdc9030df626271` |

The serving overlay copied only the monitoring entry-point/API integration and
new monitoring modules onto the existing serving image. It retained the model
bytes, feature configuration, transformation code and dependencies. Its
`laia.source-state` label explicitly identifies an uncommitted monitoring
overlay; the inherited Git revision alone must not be presented as its full
source identity. The source manifest and overlay digest identify the added
code. No synthetic fixture model replaced the team's serving model.

## Encrypted connections and access

- VM2 sends authenticated events to `https://10.17.0.166/ingest`.
- VM3 scrapes protected producer metrics at `https://10.17.0.230/metrics`.
- Central health/report ingress is `https://10.17.0.166`.
- Grafana is `https://10.17.0.166:8443/d/laia-flight-monitoring`.
- Service ports and databases remain internal or on host loopback. The existing
  public production port `8000` and business route were retained.

A private CA signs separate IP-SAN certificates for VM2 and VM3. Shipper,
Prometheus and blackbox explicitly trust its public certificate and retain
certificate-chain/IP checks. The CA private key and developer SSH material
were not uploaded. Generated service credentials were installed in protected
server files; temporary upload copies were removed after comparison with the
installed files. No credential values or credential-file hashes are in this
report.

The public CA's SHA-256 DER fingerprint is
`67f8eb292d000422401e878e7e7350052cc2385f3f9fd487d77764715703afb8`.
An operator must separately trust this public CA in their browser/system before
normal browser access. No system/browser trust store was modified during
commissioning. Grafana access currently allows the verified VPN client
`10.11.0.148` and the monitoring host itself; additional team VPN addresses need
an explicit access-list update. Credential retrieval and browser setup are
described in the [deployment guide](3_VM_DEPLOYMENT.md).

## Executed validation

| Check | Observed result |
| --- | --- |
| Full local regression, including Docker rollout/recovery | 492 passed, 2 Linux-only skips |
| Ruff / Mypy | Passed; 32 Python source files |
| Four workflows and embedded shell | Actionlint / ShellCheck passed |
| Actual VM2 business backend and proxy | HTTP 200, monitoring ready |
| VM3 central and Grafana HTTPS | HTTP 200, CA chain and IP verified |
| Independent VPN client HTTPS/business checks | Passed |
| Prometheus active targets | 7; all up |
| Independent HTTPS health probes | 2; both successful |
| Loaded alert rules | 11 |
| Authenticated Grafana dashboard | 17 panels |
| Grafana datasource health | OK |
| Actual local alert receiver | 2 firing and 2 resolved alerts received |

Notifications observed during producer commissioning reached the private
receiver through Prometheus and Alertmanager. That receiver stores sanitized
events on VM3; it does not send mail or chat messages to team members.

### Isolated cross-VM exercise

The nonce `20261106-e160-01` identified separate diagnostic containers and
volumes. They never mounted the production spool or central production ledger.
VM3 temporarily accepted only VM2 POST requests at an exact TLS diagnostic
route and forwarded them to a loopback-only diagnostic receiver.

1. The candidate serving image loaded the unchanged team model. Its real Flask
   prediction handler and monitoring hook recorded one complete synthetic
   scheduled-flight identity into the diagnostic producer spool.
2. The actual transport sent that event over verified TLS from VM2 to VM3.
   Explicitly resending its original payload returned zero inserts and one
   duplicate. The receiver retained exactly one prediction.
3. Restarting the diagnostic producer retained its checkpoint at one; its queue
   remained empty and it did not create a second prediction.
4. A CSV without an internal prediction ID matched that flight and inserted one
   label. Reimporting the same CSV/publication timestamp returned one duplicate
   and zero inserts.
5. Restarting the diagnostic receiver retained its prediction and label.
   Snapshots hid the label before its availability timestamp and exposed it
   afterward. SQLite integrity checks passed.
6. The diagnostic request ID was absent from both production databases. Both
   production ledgers contained zero predictions at this commissioning check;
   they were not seeded with the local demonstration's 120 records.
7. The temporary route, diagnostic containers and their volumes were removed
   after checking their captured IDs and unique labels. Only the temporary
   include was removed from the new monitoring site, preserving other content.
   Final service health checks passed afterward.

The first isolated producer attempt found a root-owned new diagnostic volume;
the application correctly failed to open it. Only that nonce-labeled volume
was assigned to UID/GID `10001`, and the complete exercise then passed. The
actual production volume had already been initialized through the separate
monitoring initializer and passed its permissions/schema checks.

An initial constrained Windows test invocation could not access loopback/MSYS
cryptographic system objects. The final regression used the required local
network/crypto permissions and passed. No application workaround disabled TLS
verification or bypassed persistence checks.

Sanitized server evidence remains in
`/srv/laia/monitoring-backups/vm-validation-20261106.json` on VM3 and
`/srv/laia/monitoring-backups/producer-validation-20261106.json` on VM2.
Those runtime paths are not repository interaction records.

## Remaining boundaries

- Actual evaluator result files and their release schedule have not been
  supplied for acceptance. The CSV/JSONL importer exists; live model-quality
  reporting awaits real predictions and released outcomes. Alert thresholds
  remain examples until calibrated on permitted development evidence.
- Email/chat recipients are not configured. The private receiver demonstrates
  delivery without sending messages to other people.
- No Git commit, push, PR or hosted workflow run was performed. The production
  deployment changes exist locally and on the commissioned hosts. Integrate
  the source patch through the team's review process before the next ordinary
  release so that future releases preserve monitoring startup and storage.
- Representative load, a whole-VM reboot and off-host restoration were not
  exercised. Container restart tests do not establish those properties.

See the [operator guide](1_LOCAL_MONITORING.md),
[deployment guide](3_VM_DEPLOYMENT.md), and
[scoped integration review](proposals/0_PRODUCTION_INTEGRATION_REVIEW.md).
