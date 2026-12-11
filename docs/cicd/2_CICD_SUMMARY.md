# Implemented CI/CD architecture

## Local public-PR admission update — 11 December 2026, @jnmonsanto

The new [external-PR policy](../../.github/workflows/close_external_prs.yml)
closes opened/reopened PRs from non-collaborators on a hosted runner without
checkout. Independently, [CI](../../.github/workflows/1_ci.yml) uses the trusted
base-branch `pull_request_target` definition and a hosted collaborator check
before either self-hosted job may check out the PR head. API failures block
admission; develop pushes/manual runs retain their behavior. The overview below
includes all five local workflow definitions, while distinguishing these
unpublished changes from observed live configuration. See the
[trust boundary and public-exposure prerequisites](9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md#public-repository-pr-admission-follow-up--11-december-2026).

Reconciled **11 December 2026** for José Nuno Monsanto (`@jnmonsanto`) against
`final-steps` at `72564e2` plus local changes, all five workflow files and
the release-helper evidence from the earlier audit.
This supersedes the initial `4429874` Iris-era overview. Source review and
the separately supplied live GitHub observations below are distinct evidence;
neither is a fresh workflow execution or VM acceptance test.
The baseline-catalog copy is present in this checkout; its presence does not
establish which workflow definition is active on GitHub's default branch.
Dated [October commissioning](5_CI_VALIDATION_AND_COMMISSIONING.md) and
[November training evidence](8_UNIFIED_TRAINING_COMMISSIONING.md) remain history.

**Branch boundary:** this branch releases the four mixed-feature frozen
predictors under `configs/finalists/`, not the operational cascade. Later
`feat/probabilistic-delay-features` records (including `70b7675`, operational
DVC candidates, history seeds and Q4 handoffs) describe another branch.
Their carryover in shared memory does not add those implementations here.
The parent session supplied the following fresh GitHub observations; no VM
state or current registry alias was inspected.

## Live GitHub evidence — 11 December 2026

Provenance: parent session's read-only GitHub/API and artifact inspection,
approximately **13:22–13:26 WET**, supplied to this documentation audit.
Default branch: **`main`**.

**Activation refreshed at 16:59 UTC in this documentation interaction:**
repository remains **private**, default branch `main`; CI/Staging active,
Delivery/Deployment manually disabled. A direct `main` file listing contains
only the four release workflows, and published CI still uses `pull_request`.
The new moderation workflow and trusted-base hosted CI gate are not live yet.
The historical run IDs below were not re-executed by this documentation task.

| Workflow record | Observed state | Latest supplied run evidence |
| --- | --- | --- |
| CI (`1_ci.yml`) | `active` | [48102274074](https://github.com/LAIA-Project/LAIA/actions/runs/48102274074), develop `264dc08`, success, December 8 |
| Delivery (`2_delivery.yml`) | `disabled_manually` | [48111304768](https://github.com/LAIA-Project/LAIA/actions/runs/48111304768), successful `workflow_run`, December 8 16:52 UTC |
| Staging (`3_staging.yml`) | `active` | [48114740458](https://github.com/LAIA-Project/LAIA/actions/runs/48114740458), success, December 8 17:09 UTC |
| Deployment (`4_deployment.yml`) | `disabled_manually` | [48107944920](https://github.com/LAIA-Project/LAIA/actions/runs/48107944920), failed December 8 16:36 UTC at **Find staged release with identical content** |

The failed Deployment preceded successful Delivery/Staging; no newer Deployment
was found among the inspected latest runs. Thus the mixed-feature release
**completed Q4 and Staging**, but successful production promotion is not
established. Current manual disabling also means the source trigger diagram
below is not an assertion that the entire chain is presently enabled.
Legacy filename records `2_continuous_delivery.yml`,
`3_continuous_staging.yml` and `4_continuous_deployment.yml` also reported
`active`; the 16:59 default-branch listing confirms those files are absent.
Registry entries alone do not prove execution. The active platform-managed
`Copilot` reviewer (`dynamic/agents/copilot-pull-request-reviewer`) is a separate
GitHub service, not a workflow YAML maintained here; this checkout does not
define its triggers, runner or review policy.

The successful Delivery artifact identifies **ExtraTrees**, evaluated on
**1,725,357 common Q4 rows**, with macro-F1 **0.351930**, severe precision
**6.74%**, severe recall **33.65%** and accuracy **57.49%**. Candidate evidence
pins MLflow version **13** and the published image digest; see
[all four Q4 results and exact bindings](7_CONFIGURABLE_DELIVERY.md#verified-mixed-release-q4-and-staging--8-december-2026).
This supersedes earlier pending/unverified mixed-release Q4 statements, not
the separate later operational cascade's unrun Q4. GitHub artifacts are dated
release evidence, not proof of today's running image, aliases or telemetry.

## System boundaries and execution placement

**Local search/train/validation → reviewed frozen bundle → VM1 self-hosted CI → VM1
Delivery → VM1 Staging → separately reviewed main promotion → VM2 Deployment.**
VM3 observes production; it does not initiate training or promotion.

```mermaid
flowchart TD
    DevData[DVC development snapshot or explicit local archives] --> Local[Local notebook or CLI: search, train, validate]
    Local --> Bundle[Review and adopt frozen manifest, experiment, audits and blobs in Git]
    Bundle --> PR[PR to develop]
    PR --> Authorize[GitHub-hosted authorization: repository collaborator check]
    PR -. opened or reopened .-> Moderate[GitHub-hosted moderation: close non-collaborator PRs]
    Authorize -->|collaborator only| CI[VM1 self-hosted CI: software, containers, monitoring and PR bundle contract]
    CI --> Review[Team review and merge]
    Review --> PushGate[GitHub-hosted authorization: accept trusted push]
    PushGate --> PushCI[Develop push CI on VM1]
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
| GitHub-hosted `ubuntu-latest` | PR moderation and CI authorization | No checkout, no PR-code execution or VM access; separate moderation write token and read-only CI token |
| VM1 self-hosted CI (`flight-training`) | Source/configuration checks, synthetic fixtures, runtime/monitoring integration checks; PR frozen-contract job | PR code executes only after positive hosted authorization; no real BTS pull or GHCR publication in CI |
| VM1 | MLflow/registry and backing storage, DVC store, separate `flight-training`/`flight-staging` runners, persistent staging API | Current Delivery does **inference**, not model fitting; runner label is historical |
| VM2 | `flight-production`, exact serving image, persistent SQLite spool and independent shipper | No training; preinstalled monitoring image/config/secrets required |
| VM3 | Central v4 prediction/label ledger, reports, Prometheus/Grafana/Alertmanager and probes | Independently operated stack; not an Actions workflow or automated CT controller |

Use the [VM inventory](../vm/1_VM-configs.md) for last-reported addresses/resources.
The [stale-IP template warning](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning)
still applies. SQLite prediction storage is separate from MLflow's PostgreSQL.
Current serving is Flask, not the original proposed FastAPI/Parquet/Evidently stack.

## Workflow triggers, resources and permissions

This is the **local source contract**, not current remote enablement.
GitHub uses the trusted target-branch definition for `pull_request_target`;
`workflow_run` and the moderation workflow need appropriate default-branch
publication. Integrating only this task branch does not activate the changes.

| Workflow | Purpose and accepted event | Runner and timeout | Concurrency / permissions |
| --- | --- | --- | --- |
| [Close External PRs](../../.github/workflows/close_external_prs.yml) | Close non-collaborator PRs; `pull_request_target` types `opened`, `reopened`, **any base branch** | GitHub-hosted `ubuntu-latest`; 5 min; no checkout | No explicit concurrency group; only `pull-requests: write` |
| [CI](../../.github/workflows/1_ci.yml) | Check code/configuration/runtime/monitoring and PR frozen contracts; `pull_request_target` to `develop` (default activity types: opened, synchronize, reopened), `push` to `develop`, or `workflow_dispatch` | Hosted `authorize`: `ubuntu-latest`, 5 min; authorized `test` and PR-only `finalist-contract`: **VM1**, `[self-hosted, flight-training]`; `test` 20 min, contract no explicit job timeout | `ci-${PR number or github.ref}`, cancel older; only `contents: read` |
| [Delivery](../../.github/workflows/2_delivery.yml) | No-fit Q4 evaluation, MLflow registration, image/candidate publication; `workflow_run` after successful **CI push** on `develop`, exact workflow path and same head repository | **VM1**, `[self-hosted, flight-training]`; 480 min; inference containers 4 CPU, `4g`, 256 PIDs | `training`, no cancel; `contents: read`, `packages: write` |
| [Staging](../../.github/workflows/3_staging.yml) | Candidate identity/smoke checks and persistent staging service; `workflow_run` after successful same-repository Delivery with expected path; candidate provenance rechecked | **VM1**, `[self-hosted, flight-staging]`; 15 min; smoke/persistent API 1 CPU, `1g`, 256 PIDs | `staging`, no cancel; `contents/packages/actions: read` |
| [Deployment](../../.github/workflows/4_deployment.yml) | Matching staged-release rollout and monitoring/shipper verification; `push` to `main` in `LAIA-Project/LAIA` | **VM2**, `[self-hosted, flight-production]`; 20 min | `production`, no cancel; `contents/packages/actions: read` |

### Commit, PR and merge event map

| User action | Destination | Direct workflow/job execution | Downstream effect |
| --- | --- | --- | --- |
| Commit locally, without pushing | Any | None | GitHub has not received a push |
| Push task-branch commits without an open develop PR | Task branch | None of these five workflows | No release |
| Open/reopen PR | `develop` | Moderation plus CI hosted `authorize`; collaborators then run `test` and `finalist-contract` on VM1 | PR CI is never accepted by Delivery |
| Update PR with more commits (`synchronize`) | `develop` | CI authorization and both VM1 jobs if authorized; no moderation rerun | No release |
| Open/reopen PR | `main` or another target | Moderation only | No configured main-targeting PR CI; do not infer a production test gate |
| Update PR with more commits | `main` | None of these five workflows | No release |
| Merge PR, or directly push | `develop` | Push-CI `authorize` and `test`; PR-only contract skipped | Accepted successful push-CI → Delivery → successful Delivery → Staging, **when enabled** |
| Merge PR, or directly push | `main` | Deployment, **when enabled** | Requires successful, unexpired staging evidence for identical Git tree; no refit/new CI run |
| Close PR without merging | Any | None of these five workflows | No destination-branch push |
| Dispatch CI manually | Selected available ref | `authorize` accepts non-PR event, then `test`; PR contract skipped | Manual CI does not qualify for Delivery |

A merge produces a destination-branch **push**; neither `closed` PR events nor
local commits are release triggers. Direct develop/main pushes have the same
technical trigger as merges but violate the standing reviewed-PR policy.
The table does not grant permission to push, merge, enable or dispatch anything.
Current manual disabling interrupts Delivery/Deployment despite their YAML.

PR CI and manual CI do **not** enter accepted Delivery. There is no current
manual Deployment input, `main` PR CI trigger, path filter, scheduled training
workflow or monitoring-triggered retraining. A documentation-only develop push
also runs the chain. Separate concurrency groups serialize their own stage,
not all work across VM1: resource coexistence remains an operational concern.
Review/approval is team policy; these YAML files do not themselves establish
GitHub branch protection or an environment approval gate.

## 1. Self-hosted CI: what is actually checked

The two code-executing CI jobs run on VM1's `flight-training` runner, following the
[explicit runner decision](9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md).
The separate hosted `authorize` job checks repository collaborator status for
PRs without checkout; both VM jobs require its explicit positive output.
The trusted base workflow is used, then the authorized PR head SHA is checked
out without persisted credentials. Non-collaborators/API failures cannot
reach VM jobs. Push/manual events are admitted without a PR-author lookup.
This keeps heavy checks off hosted Actions but queues with other VM1 work.
The team moved CI onto its VMs to avoid consuming the private repository's
included GitHub-hosted compute allowance and potential paid overage, enabling
frequent checks. The billed resource is runner usage, not `GITHUB_TOKEN` or
personal-access-token use. GitHub still orchestrates the workflows; artifact/
package storage and maintaining the VMs remain separate cost considerations.

The move also supports the team's security objective: execution can stay
beside private data, MLflow and DVC with controlled internal connectivity,
credentials and separate staging/production roles, rather than opening those
services to hosted runners. Self-hosting alone does not enforce those controls
or make CI safer: persistent Docker-capable runners can expose the host,
internal network and residual credentials to workflow code. Labels only route
jobs; trusted contribution admission, least privilege and runner hardening are
still required. See the [decision rationale and safeguards](9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md#security-rationale-and-trade-off).

The hosted gate permits only collaborator PR code onto the private VM; this
is not isolation from trusted collaborator code. The original decision assumed
a private repository; the new gate is local/unpublished. Public exposure still
requires appropriate trusted-branch integration, runner/workflow review and
rotation of exposed credentials; deleting a file does not erase Git history.
The runner has no passwordless sudo:
monitoring initialization changes the group of fresh secret files through a
network-disabled, capability-restricted throwaway container, then applies
`chmod 0640`; secret values are not printed.

The `test` job uses Python 3.10, Node 22 for workflow-policy script tests,
and installs full flight-development plus tracking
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

The separately gated `finalist-contract` job runs **only on develop-targeting PRs**.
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

Source review establishes **what the checkout implements**; the dated GitHub
section separately establishes observed workflow states and run conclusions.
It does not establish byte-for-byte default-branch definition parity.
`workflow_run` needs the appropriate
default-branch definitions; syncing `main` itself triggers Deployment. Historical
VM checks, current GitHub run/attempt evidence, registry state and source review
must remain separate. Model-study results are not release approval.

No automated vulnerability scan, representative load/SLA gate, enforced
champion-regression veto, monitoring-triggered retraining or automatic VM3 image
rollout appears in these five workflows. Monitoring alerts do not automatically
change a model. Local search optimizations are described in the
[model-development process](../model-development/TEMPORAL_LARGE_SEARCH.md);
they are not VM fitting stages.

### Outstanding read-only acceptance checks

These are remaining/revalidation checks to authorize and perform, **not new
results of this audit**; the supplied GitHub observations above cover only
their expressly recorded subset.
Do not dispatch workflows, send classification/label requests, restart services
or install anything merely to inspect the system.

| Location | Evidence to collect without changing service state |
| --- | --- |
| GitHub | Revalidate enabled/disabled states and deployed definitions of all five local workflows, including unpublished moderation/gate changes; exact CI/Delivery/Staging/Deployment run IDs, attempts and conclusions; artifact expiry; configured nonsecret variables and required reviews/checks. Never retrieve secret values. |
| VM1 | Runner account/group/service state and idle/busy status; `dvc --version` under the training account; read/traverse permission on `/srv/laia/dvc-store`; free disk/RAM; writable release directory; current `laia-staging` digest/ports/resource limits; authenticated MLflow read access and candidate/version/alias consistency. Do not use `dvc pull` as a read-only check. |
| VM2 | Installed source bundle and image digests; `flight-api` identity, ports, resource/mount metadata and GET `/health`; safe permission metadata for provisioned paths; `producer_runtime verify` and request/label queue status; compare ACK progression with central receipt, not just an empty local queue. Avoid full environment/secret output. |
| VM3 | Stack/container identities; authenticated Prometheus targets/rules and Grafana provisioned dashboard; effective discovery/proxy/certificate addresses; central ledger counts/windows and receiver evidence; backup/restore records and export cron/log/sidecar metadata. |

Use the [monitoring check sequence](../monitoring/0_ARCHITECTURE.md#read-only-vm-verification-still-required)
and [DVC commissioning caveats](../dvc/0_SETUP_AND_USAGE.md#not-done-yet).
This documentation follow-up performed only the expressly described read-only
GitHub workflow/visibility/default-branch checks at 16:59 UTC; it did not run
workflows, inspect VMs or repeat runtime acceptance.
