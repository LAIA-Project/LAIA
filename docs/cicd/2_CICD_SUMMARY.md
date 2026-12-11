# Implemented CI/CD architecture

> Use the [system and experiment map](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md#ci-and-vm-topology) for the 11 December cascade workflow and VM roles. Historical workflows below retain their original scope.

> **11 December 2026 status:** The account below is a historical
> schedule-only frozen-model release description, not the current local
> operational-cascade chain. The new local path is Q4 no-fit evaluation →
> same-source CI admission and Delivery → seed-aware Staging →
> matching-tree Deployment. Legacy jobs are disabled locally; Delivery and
> Deployment were disabled remotely, and the new path has not run end to
> end. See the [current lifecycle and workflow map](../planning/PROJECT_LIFECYCLE.md#7-local-ci-and-the-intended-release-sequence)
> and [README release prerequisites](../../README.md#local-operational-cascade-release-path).

Revised **8 December 2026** for José Nuno Monsanto (`@jnmonsanto`) against the
four workflow files and called Python helpers in the current working tree.
This supersedes the initial `4429874` Iris-era overview. It is a source review,
not a fresh GitHub run, remote-settings inspection or VM acceptance test.
The checkout includes unpublished changes; in particular Delivery's additional
baseline-catalog copy must not be assumed present on the default branch.
Dated [October commissioning](5_CI_VALIDATION_AND_COMMISSIONING.md) and
[November training evidence](8_UNIFIED_TRAINING_COMMISSIONING.md) remain history.

## System boundaries and execution placement

**Local search/train/validation → reviewed frozen bundle → VM1 self-hosted CI → VM1
Delivery → VM1 Staging → separately reviewed main promotion → VM2 Deployment.**
VM3 observes production; it does not initiate training or promotion.

```mermaid
flowchart TD
    DevData[DVC development snapshot or explicit local archives] --> Local[Local notebook or CLI: search, train, validate]
    Local --> Bundle[Review and adopt frozen manifest, experiment, audits and blobs in Git]
    Bundle --> PR[PR to develop]
    PR --> CI[VM1 self-hosted CI: software, containers, monitoring and PR bundle contract]
    CI --> Review[Team review and merge]
    Review --> PushCI[Develop push CI]
    PushCI -->|successful same-repository push only| Delivery[VM1 flight-training: verify bundle and infer on Q4]
    Q4[DVC Q4 pointer and VM1 store] --> Delivery
    Delivery --> Registry[MLflow: all finalists, one exact registered winner]
    Delivery --> Image[GHCR: runtime image by digest]
    Image --> Stage[VM1 flight-staging: identity, smoke and persistent API]
    Registry --> Stage
    Stage --> Staged[Passing release chain and staging alias]
    Staged --> Main[Separately reviewed merge to main]
    Main --> Deploy[VM2 flight-production: matching-tree digest rollout]
    Deploy --> Spool[VM2 persistent spool and separate shipper]
    Spool -->|authenticated HTTPS| VM3[VM3 delayed-label monitoring]
    Deploy -. after rollout and forwarding checks .-> ProductionAlias[Best-effort production alias]
```

| Location | Implemented responsibility | Boundary |
| --- | --- | --- |
| Developer machine | Chronological encoding/policy/parameter search, final seed fits, validation and frozen exports | No automatic adoption, upload or deployment; DVC is optional despite being the local default |
| VM1 self-hosted CI (`flight-training`) | Source/configuration checks, synthetic fixtures, runtime/monitoring integration checks; PR frozen-contract job | PR code executes on the private runner; no real BTS pull or GHCR publication in CI |
| VM1 | MLflow/registry and backing storage, DVC store, separate `flight-training`/`flight-staging` runners, persistent staging API | Current Delivery does **inference**, not model fitting; runner label is historical |
| VM2 | `flight-production`, exact serving image, persistent SQLite spool and independent shipper | No training; preinstalled monitoring image/config/secrets required |
| VM3 | Central v4 prediction/label ledger, reports, Prometheus/Grafana/Alertmanager and probes | Independently operated stack; not a fifth Actions workflow or automated CT controller |

Use the [VM inventory](../vm/1_VM-configs.md) for last-reported addresses/resources.
The [stale-IP template warning](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning)
still applies. SQLite prediction storage is separate from MLflow's PostgreSQL.
Current serving is Flask, not the original proposed FastAPI/Parquet/Evidently stack.

## Workflow triggers, resources and permissions

| Workflow | Accepted event | Runner and timeout | Concurrency / permissions |
| --- | --- | --- | --- |
| [CI](../../.github/workflows/1_ci.yml) | PR targeting `develop`, push to `develop`, or `workflow_dispatch` | `[self-hosted, flight-training]`; `test` job 20 min; PR-only `finalist-contract` has no explicit job timeout | `ci-${github.ref}`, cancel older; `contents: read` |
| [Delivery](../../.github/workflows/2_delivery.yml) | Completed successful **CI push** on `develop`, correct workflow path and same head repository | `[self-hosted, flight-training]`; 480 min; inference/staging containers 4 CPU, `4g`, 256 PIDs | `training`, no cancel; `contents: read`, `packages: write` |
| [Staging](../../.github/workflows/3_staging.yml) | Successful same-repository Delivery with expected workflow path; candidate provenance rechecked | `[self-hosted, flight-staging]`; 15 min; smoke/persistent API 1 CPU, `1g`, 256 PIDs | `staging`, no cancel; `contents/packages/actions: read` |
| [Deployment](../../.github/workflows/4_deployment.yml) | Push to `main` in `LAIA-Project/LAIA` | `[self-hosted, flight-production]`; 20 min | `production`, no cancel; `contents/packages/actions: read` |

PR CI and manual CI do **not** enter accepted Delivery. There is no current
manual Deployment input, `main` PR CI trigger, path filter, scheduled training
workflow or monitoring-triggered retraining. A documentation-only develop push
also runs the chain. Separate concurrency groups serialize their own stage,
not all work across VM1: resource coexistence remains an operational concern.
Review/approval is team policy; these YAML files do not themselves establish
GitHub branch protection or an environment approval gate.

## 1. Self-hosted CI: what is actually checked

Both CI jobs run on VM1's `flight-training` runner, following the
[explicit runner decision](9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md).
This preserves hosted Actions minutes but queues with other work on that runner.
PR execution on the private VM is an accepted private-repository trust boundary,
not isolation from repository code. The runner has no passwordless sudo:
monitoring initialization changes the group of fresh secret files through a
network-disabled, capability-restricted throwaway container, then applies
`chmod 0640`; secret values are not printed.

The `test` job uses Python 3.10 and installs full flight-development plus tracking
requirements. It runs `pip check`, actionlint/embedded-shell validation, Ruff,
mypy, feature/training JSON schemas and pytest. It trains a **synthetic fixture**
for an unpublished runtime-only image, verifies its packaged model hash, exercises
Docker rollout/healthy rollback and registered-model serving compatibility, then
checks API behavior and a nonroot runtime. Those fixture fits are software tests,
not flight-model selection or release training.

It also runs promtool rule validation/scenarios and builds an **isolated local**
monitoring stack. The complete-loop validator exercises that stack; cleanup runs
even after failure. Only its sanitized acceptance JSON is uploaded, when present,
as `monitoring-acceptance-<run>-<attempt>` for seven days. This neither deploys VM3
nor rebuilds the production shipper image.

The independent `finalist-contract` job runs **only on develop-targeting PRs**.
It requires the selected manifest to be tracked and invokes
[prepare_frozen_bundle --check](../../scripts/training/prepare_frozen_bundle.py).
It validates experiment/configuration/audits and hashes artifact bytes without
deserializing predictors or fetching data. Push/manual CI skips this job;
Delivery repeats bundle verification before Q4 acquisition.

## 2. Delivery: frozen inference, tracking and packaging

1. Check out the successful upstream CI's exact `head_sha`, not the moving
   default-branch checkout. Authenticate to MLflow and check runner storage.
2. Select the reviewed tracked manifest using `LAIA_FINALIST_MANIFEST`
   (default `configs/finalists/manifest.json`). Its embedded experiment is the
   release configuration; local preset edits alone do not replace it.
3. Build the pinned isolated inference environment. Verify/copy the bundle
   with checkout read-only and network disabled. For `best_validation`, stage
   selected weights plus all-seed audits; legacy retains all declared seeds.
4. Require runner DVC **3.67.1**, override `vm1` locally to `/srv/laia/dvc-store`,
   and pull only `data/raw/bts_q4.dvc`. Read the October–December filenames from
   its restored manifest. Mount Q4 and the prepared bundle read-only.
5. [frozen_delivery.py](../../scripts/training/frozen_delivery.py) revalidates the
   bundle, loads trusted predictors and scores one common full eligible Q4
   population. New-policy bundles evaluate one validation-selected artifact per
   family; legacy aggregates each family's seeds and deploys its declared member.
   Rank by macro-F1, delayed precision, severe recall, then model name. There is
   **no fitting, grid/encoding/seed search or configured minimum-score gate in
   this frozen evaluator**. Q4 chooses a family, so it is selection evidence,
   not an independent final test.
6. Log every finalist in MLflow and register only the exact winner. Record Q4
   pointer MD5 and evaluated-population identity separately. Copy the winning
   predictor/config bytes into an allowlisted runtime build context, build/push
   to GHCR and bind the returned digest in `candidate.json`.

No whole checkout, raw data, credentials, notebook or MLflow client enters the
runtime context. Serving loads the packaged predictor once and does not resolve
a mutable registry alias on startup. See [bundle admission and DVC lineage](7_CONFIGURABLE_DELIVERY.md)
and [optional local DVC use](../dvc/0_SETUP_AND_USAGE.md).

## 3. Staging: validate and keep a real service

Staging downloads `release-candidate-<Delivery-run>-<attempt>` from the **exact**
upstream run. [release.py](../../scripts/deployment/release.py) checks repository,
source SHA/tree, CI push provenance, successful Delivery/attempt, model/config
hashes and immutable image identity. After admission, Staging checks out candidate
source and verifies its tree.

The image's model/config checksums and OCI revision must match. A throwaway
loopback container runs [API smoke checks](../../scripts/deployment/smoke_api.py):
`/health`, `/classify` and order/fallback/error behavior, not retired `/predict`
routes. The API also exposes `/openapi.json`, but this smoke helper does not
request it. Cleanup must pass before replacing `laia-staging`
on `127.0.0.1:8001`; failed new-service smoke attempts to restore its previous
image. Staging does not write synthetic observations into the production ledger.

A staging record is attempted after admission, including failed checks.
Passing checks, cleanup, persistent-service replacement, record persistence,
exact-version `staging` alias approval and registry-client cleanup are required
before uploading `staged-<tree>`. A healthy service can remain if registry approval
fails, but it does not become an accepted staged artifact. Docker and MLflow
operations are not one transaction.

## 4. Production promotion and failure semantics

A push to `main` does **not** train or rebuild. It resolves that commit's tree,
selects a successful, unexpired `staged-<tree>` artifact, downloads its exact
run/artifact ID and verifies the candidate/staging checksum chain and successful
upstream workflow identities. Different commit SHAs can qualify only with
identical Git trees. Additional documentation or memory changes also change
the tree; a stale staged image is not a match.

Before rollout, [producer_runtime.py](../../scripts/deployment/producer_runtime.py)
validates the installed immutable monitoring image, fixed external spool,
host secret/CA paths and authenticated HTTPS target; it initializes/checks the
spool and starts the independent shipper using `--no-build`.
[rollout.py](../../scripts/deployment/rollout.py) verifies image revision, model
bytes and nonroot identity before stopping the old service. It checks spool
schema/access and performs candidate functional predictions **without monitoring**.
The real monitored service is checked via GET readiness/config identity, so
synthetic deployment predictions do not pollute production observations.

| Condition | Implemented result |
| --- | --- |
| Worse model score or comparison unavailable | Warning only; does not block rollout |
| Candidate/readiness failure inside rollout | Attempts to restore and verify the exact previous container with its original ports/mounts/environment; failure remains a failed job |
| No previous service / unsuccessful restore | No guaranteed recovery; `failed` or `rollback_failed` evidence is retained |
| Forwarding-runtime verification fails **after** healthy rollout | Job fails; no automatic API rollback at this later step |
| Production MLflow alias update fails | Best-effort (`continue-on-error`); healthy deployment may succeed with stale registry alias |
| Release-record persistence/upload/cleanup fails | Can fail the workflow after service replacement; not a transactional rollback |

Successful rollback is `rolled_back`, not a successful new deployment.
`deployment.json.result` mirrors the rollout result: it can say `deployed`
while the workflow fails a later forwarding check. Inspect the monitoring
outcomes and workflow conclusion as well; the record does not capture the
best-effort production-alias step's outcome.
The production alias update is attempted only after rollout and forwarding checks
succeed. That forwarding check validates local configuration/status; it does
**not** prove VM3 receipt, zero backlog, label delivery or an end-to-end remote
health check. Keep these operational checks distinct from
[dated monitoring acceptance](../monitoring/2_VALIDATION.md).

**Network/resource caveat:** persistent staging explicitly binds loopback and
limits CPU/RAM. Production currently calls rollout without `--bind-address`,
whose default publishes `0.0.0.0:8000`; it supplies no explicit API CPU/RAM/PID
limits there. A reported Nginx route is not proof of loopback-only exposure or
resource enforcement. Host firewall/proxy restrictions need independent evidence.
This documentation revision does not change those settings.

## Release evidence, retention and recovery

| Evidence | Contents / retention |
| --- | --- |
| `candidate.json` | Release `r<Delivery-run>-<attempt>`; repository/source SHA/tree/CI run; Delivery run/attempt; model/config SHA256; exact MLflow run/version; image digest; null predecessor |
| `staging.json` | Release, result, Staging run/attempt/time, SHA256 of candidate bytes |
| `deployment.json` | Rollout result/image/previous-image details, monitoring preparation/verification outcomes, Deployment run/time, SHA256 of staging bytes |
| GitHub artifacts | `release-candidate-<run>-<attempt>`, `training-report-<run>-<attempt>`, `staged-<tree>`, `deployed-<release>-<run>-<attempt>`; 90 days |
| Host release records | `/srv/releases/<release-id>/`; required writable storage in the workflow, not an optional production warning |

The historical `training-report` name now contains frozen-evaluation evidence.
Artifact retention can expire; persistent records alone do not guarantee image
availability, backup restoration or a working recovery procedure.
The release helper supports explicitly verified archived recovery bundles,
but the current Deployment YAML does **not** expose manual dispatch or a
`source_sha`/recovery input. Do not follow old manual-run instructions or bypass
tree matching. Recovery, remote changes and reruns need separate authorization.

## Implementation versus acceptance

This review establishes **what the checkout implements**, not whether the same
workflow definitions are active remotely. `workflow_run` needs the appropriate
default-branch definitions; syncing `main` itself triggers Deployment. Historical
VM checks, current GitHub run/attempt evidence, registry state and source review
must remain separate. Model-study results are not release approval.

No automated vulnerability scan, representative load/SLA gate, enforced
champion-regression veto, monitoring-triggered retraining or automatic VM3 image
rollout appears in these four workflows. Monitoring alerts do not automatically
change a model. Local search optimizations are described in the
[model-development process](../model-development/TEMPORAL_LARGE_SEARCH.md);
they are not VM fitting stages.
