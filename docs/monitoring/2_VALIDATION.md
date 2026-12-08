# Local monitoring validation — 6 November 2026

## Reading the evidence chronologically

The results below remain the original 6 November local evidence, not current
v4 counts. The [server commissioning](4_VM_VALIDATION_2026-11-06.md) records
the separate 492-test/cross-VM exercise. Bruno Su Du's
[7 December work summary](6_MONITORING_WORK_SUMMARY_PT.md) subsequently records:

| Date | Later recorded evidence |
| --- | --- |
| 8 Nov | Package-layout monitoring image replaced on VM2; Deployment succeeded. |
| 24 Nov | Leaderboard/v4 review follow-ups: 771 passed/24 skipped; Ruff, Mypy, promtool passed. |
| 25 Nov | Image from `ccb85f0` loaded on VM2/VM3; 74 requests/10,050 predictions verified in the v3 backup; coordinated v4 cutover and production Deployment succeeded. |
| 30 Nov | Manual old-IP/Nginx/certificate/target repair; new VM2 sandbox classification and label delivery passed, readiness healthy and no shipper backlog reported. |

These are attributed historical records, not tests rerun on 8 December.
The current source has 13 rules (nine non-host/four host), whereas the 11 rules
and 17 panels below are historical measurements. No installed node exporters,
representative load test, planned whole-VM reboot or off-host restore is
established. Thresholds remain uncalibrated; class-only ledgers do not provide
probability ROC/PR. The source/host IP mismatch is documented in the
[deployment warning](3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning).

## Original local validation scope

These checks ran against the uncommitted working tree on
`codex/monitoring-local-loop`, based on `6d67a061cac2c11e43451d551ec9fef4cebe13f4`.
They are local implementation evidence, not a hosted GitHub Actions run,
production release, real flight-model evaluation or VM deployment.

## Executed checks

| Check | Observed result |
| --- | --- |
| Complete Python suite, including actual Docker rollout/recovery | 425 passed, 2 skipped |
| Dependency compatibility | `pip check` passed |
| Python lint and types | Ruff and Mypy passed; 31 source files checked |
| All four workflows and embedded shell | Actionlint 1.7.12 / ShellCheck passed |
| CI shell syntax | All 15 run blocks passed Bash syntax checks |
| Prometheus alert rules and scenarios | 11 rules validated; trigger/recovery scenarios passed |
| Local images | Monitoring and synthetic flight-serving images built |
| Local complete stack | Eight long-running services healthy/running; initialization exited successfully |
| Prometheus targets | Seven healthy targets, including two HTTP availability probes |
| Grafana | Authenticated provisioned dashboard with 17 panels |
| Notification path | Prometheus → Alertmanager → private local receiver passed |

The two skipped tests require Linux-specific symbolic-link and directory/ACL
semantics. All three opt-in Docker deployment/recovery cases ran against our
fresh trusted fixture image. That image carries the base commit identifier and
a `local-uncommitted` validation label, not an approved release identity.

## Full-stack delayed-label scenario

`python -m scripts.monitoring.validate_monitoring_stack --timeout 180` passed from 09:54:03
to 09:55:35 UTC, using actual localhost HTTP requests and Compose services:

1. Confirmed that alerts were restricted to the private local receiver.
2. Submitted 120 synthetic predictions and 40 invalid requests. Checked durable
   forwarding, request/prediction counts and pending-label state.
3. Imported 120 delayed synthetic labels and observed airline-specific
   degradation. A fresh synthetic origin distinguished this run's alert.
4. Verified seven scrape targets, 11 rules, two successful health probes and
   the authenticated 17-panel dashboard.
5. Observed the origin-specific firing alert actually reaching the receiver.

The sanitized result is in Git-ignored
`artifacts/monitoring/stack-validation.json`. Injected degradation tests the
monitoring plumbing; its metrics do not measure real flight-model quality.

## Central-outage isolation

A local exercise passed from 09:58:57 to 09:59:15 UTC. While the central
monitoring container was stopped, inference returned a successful prediction
and accumulated a durable unsent event. After restart, the shipper drained the
queue and the central ledger contained exactly one copy of the request ID.
All services were restored. The sanitized result is
`artifacts/monitoring/outage-validation.json`.

Automated tests also cover SQLite reopen/checkpoint recovery, response loss
after receiver commit, duplicate/conflicting events and labels, authentication,
late-label visibility, insufficient support and persistence-failure readiness.

## Cross-platform correction

Windows secret creation originally used CRLF. Grafana retained the carriage
return in its initial password while Python removed it. An actual login
comparison confirmed the cause. Initialization now writes LF explicitly and
has regression coverage. The existing local test credential was repaired with
Grafana's official CLI without displaying its value; normal login and dashboard
lookup passed afterward.

Linux file-backed secrets have a separate ownership requirement. The operator
guide gives explicit group/permission commands and a nonroot read preflight.
Windows success does not establish Linux ownership or real VM access.

## Real-environment acceptance remains separate

- No commit, push, PR, workflow dispatch or VM deployment was performed. The
  new CI steps are validated source, not an observed hosted workflow run.
- Configure real HTTPS ingress, serving image digest, scrape/probe addresses,
  durable storage, backups and an approved notification destination. The local
  receiver sends no external messages.
- Verify the evaluator's actual identity coverage and release format against
  the implemented BTS CSV/JSONL adapter. It requires the complete six-field
  scheduled-flight identity and rejects unknown flights or conflicting labels.
- Calibrate alert thresholds and label grace periods with development evidence
  and the actual release schedule. Defaults remain illustrative.
- Actual workload capacity, Linux exporters/permissions, reboot, off-host
  restoration and cross-host failure observation require environment checks.

See [the architecture checklist](0_ARCHITECTURE.md) and
[the operator guide](1_LOCAL_MONITORING.md) for configuration and reproduction.

## Flight-identity matching extension

The updated API records date, reporting carrier, flight number, origin,
destination and scheduled departure as separate monitoring metadata. Flight
number is not a model feature, and the classification response is unchanged.
CSV/JSONL outcomes can now be imported without internal prediction IDs.

The full-stack scenario ran again from 11:06:36 to 11:08:07 UTC. An original
BTS-style CSV matched 120 distinct flights to 120 predictions and inserted 120
labels. Repeating the import inserted zero additional labels and reported 120
duplicates. The same exercise verified all seven scrape targets, 11 alert
rules, two health probes, the authenticated 17-panel dashboard, and actual
delivery to the private local alert receiver. Sanitized evidence is in
Git-ignored `artifacts/monitoring/flight-identity-stack-validation.json`.

Both local SQLite ledgers were consistently backed up before upgrading from
schema version 2 to 3. A read-only comparison at 11:15:48 UTC confirmed that
each retained its original 86 requests and 242 predictions, and that the
central ledger retained all 240 original labels. Delivery checkpoints were
preserved or advanced. Legacy predictions retained null flight identity;
no missing flight numbers were inferred. Evidence is in Git-ignored
`artifacts/monitoring/flight-identity-upgrade-validation.json`.

An actual CSV piped to the read-only monitoring container also matched an
existing flight and returned one duplicate with zero inserts. The documented
pipe writes only to the database volume; it does not require copying input
files into the container root filesystem. Unit coverage includes CSV/JSONL
stdin and UTF-8 byte-order marks.

Matching tests cover every identity field, duplicate and conflicting outcomes,
atomic rollback, publication-time cutoffs, repeated predictions across models,
optional model filtering, forwarding metadata, legacy-ID import and schema
migration. The operator guide includes import and coordinated-upgrade steps.
The final full suite, including the three opt-in Docker cases against
`laia:monitoring-flight-identity-test`, passed 425 tests with the same two
Linux-only skips in 106.52 seconds. Ruff and Mypy also passed.
These checks use synthetic local flights; evaluator-provided data and real
deployment remain separate acceptance work.

## Subsequent server commissioning

The later server deployment and its separate cross-VM acceptance checks are
recorded in [the 6 November VM validation](4_VM_VALIDATION_2026-11-06.md). That
record includes the 492-test local regression, actual TLS/metrics/dashboard
checks, isolated delayed-label/restart exercise and remaining release/data
acceptance boundaries. The earlier local results above retain their original
scope and timing.
